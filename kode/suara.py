"""Visualizer: tinggi batang dari suara yang sedang keluar dari komputer ini, lewat PulseAudio atau PipeWire di Linux dan
WASAPI di Windows.

Suaranya hanya diubah menjadi tinggi batang, lalu dibuang: tidak disimpan dan tidak dikirim ke mana pun. Yang dibaca
adalah keluaran speaker, bukan mikrofon, dan hanya selama batangnya perlu digambar.
"""
import array, cmath, contextlib, math, os, select, subprocess, sys, threading, time, uuid

from bahasa import tr

LAJU, N, LANGKAH = 8000, 256, 400       # contoh per detik, panjang FFT, dan jarak antar hitungan (paling sering 20 per detik)
BANYAK = 40                             # pita yang dihitung; batang yang digambar mengikuti lebar notch
RENTANG = 38                            # desibel dari batang terendah sampai tertinggi
JENDELA = [0.5 - 0.5 * math.cos(2 * math.pi * n / N) for n in range(N)]
PUTAR = {n: [cmath.exp(-2j * math.pi * k / n) for k in range(n // 2)] for n in (2 ** p for p in range(1, 10))}
# batas pita dalam nomor FFT, makin tinggi makin lebar seperti pendengaran
BATAS = [1.5 * (120 / 1.5) ** (k / BANYAK) for k in range(BANYAK + 1)]
TERATAS = math.ceil(BATAS[-1]) + 1


def fft(x):
    n = len(x)
    if n == 4:
        a, b, c, d = x
        p, q, r, s = a + c, a - c, b + d, (b - d) * 1j
        return [p + r, q - s, p - r, q + s]
    a, b = fft(x[::2]), fft(x[1::2])
    b = [p * q for p, q in zip(PUTAR[n], b)]
    return [p + q for p, q in zip(a, b)] + [p - q for p, q in zip(a, b)]


def pita(contoh):
    """Kekuatan tiap pita dalam desibel."""
    # contoh genap dan ganjil dihitung sekaligus sebagai bilangan kompleks, jadi cukup FFT separuh panjang
    x = [a * b for a, b in zip(contoh, JENDELA)]
    z = fft([complex(a, b) for a, b in zip(x[::2], x[1::2])])
    kuat = []
    for k in range(TERATAS):
        p, q = z[k], z[-k].conjugate()
        kuat.append(abs(p + q - 1j * PUTAR[N][k] * (p - q)) / 2)
    out = []
    for k, (a, b) in enumerate(zip(BATAS, BATAS[1:])):
        t = (a + b) / 2         # nada rendah: beberapa pita di antara dua nomor FFT, jadi diambil di antaranya
        x = max(kuat[int(t)] + (kuat[int(t) + 1] - kuat[int(t)]) * (t % 1), *kuat[math.ceil(a):math.ceil(b)], 0)
        out.append(20 * math.log10(x + 1) + k * 14 / BANYAK)           # nada tinggi biasanya lebih lemah
    return out


class Suara(threading.Thread):
    """perlu(): panggil terus selama batangnya digambar. tinggi: [0 sampai 1], kosong kalau tidak ada suara."""

    def __init__(self):
        super().__init__(daemon=True)
        self.tinggi, self.diminta, self.bangun = [], 0.0, threading.Event()

    def perlu(self):
        self.diminta = time.monotonic()
        if not self.is_alive():
            self.start()
        self.bangun.set()

    def run(self):
        while True:
            self.bangun.wait()
            mulai = time.monotonic()
            try:
                self.dengar()
                jeda = 0
            except OSError as e:        # parec atau speaker tidak ada, atau speakernya baru dicabut
                print(tr('Visualizer tidak bisa membaca suara:'), e, file=sys.stderr)
                jeda = 60 if time.monotonic() - mulai < 5 else 2
            self.tinggi = []
            time.sleep(jeda)
            self.bangun.clear()

    def dengar(self):
        contoh, puncak, tinggi, baru = array.array('h', bytes(2 * N)), 60.0, [0.0] * BANYAK, 0
        with contextlib.closing(rekam_windows() if sys.platform == 'win32' else rekam_linux()) as rekaman:
            for data in rekaman:
                if time.monotonic() - self.diminta > 1.5:
                    return
                if not data:
                    self.tinggi = []
                    continue
                contoh, baru = (contoh + data)[-N:], baru + len(data)
                if baru < LANGKAH:
                    continue
                baru = 0
                kini = pita(contoh)
                # menyesuaikan diri dengan keras pelannya lagu
                puncak = max(max(kini), puncak - 0.12, 50.0)
                tinggi = [max(min(1.0, max(0.0, 1 - (puncak - x) / RENTANG)), lama * 0.86)
                          for x, lama in zip(kini, tinggi)]
                self.tinggi = tinggi


def rekam_linux():
    """Contoh suara (16 bit, mono, LAJU per detik) sedikit demi sedikit; None kalau setengah detik tidak ada apa-apa."""
    perekam = subprocess.Popen(
        ['parec', '--device=@DEFAULT_MONITOR@', '--format=s16le', f'--rate={LAJU}', '--channels=1',
         '--latency-msec=30', '--client-name=Susur', '--stream-name=visualizer'],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        pipa, sisa = perekam.stdout.fileno(), b''
        while True:
            if not select.select([pipa], [], [], 0.5)[0]:
                yield None
                continue
            data = os.read(pipa, 1 << 16)
            if not data:
                raise OSError(f'parec: {perekam.wait()}')
            sisa += data
            pas = len(sisa) & ~1
            if pas:
                yield array.array('h', sisa[:pas])
                sisa = sisa[pas:]
    finally:
        perekam.kill()
        perekam.wait()
        perekam.stdout.close()


def rekam_windows():
    """Sama seperti rekam_linux(), dari WASAPI loopback: salinan suara yang menuju speaker utama. Windows yang mengubahnya
    menjadi mono dan LAJU contoh per detik. Selama tidak ada yang berbunyi, Windows tidak mengirim apa-apa."""
    import ctypes
    from ctypes import byref, c_int, c_longlong, c_void_p
    from ctypes.wintypes import DWORD, UINT, WORD

    class Bentuk(ctypes.Structure):         # WAVEFORMATEX
        _fields_ = [('jenis', WORD), ('saluran', WORD), ('laju', DWORD), ('bita', DWORD), ('blok', WORD), ('bit', WORD),
                    ('tambahan', WORD)]

    def nomor(s):
        return ctypes.create_string_buffer(uuid.UUID(s).bytes_le, 16)

    def panggil(objek, urutan, jenis, *isi, hasil=ctypes.HRESULT):
        """Metode ke sekian dari objek COM; yang gagal menjadi OSError."""
        tabel = ctypes.cast(objek, ctypes.POINTER(ctypes.POINTER(c_void_p)))[0]
        return ctypes.WINFUNCTYPE(hasil, c_void_p, *jenis)(tabel[urutan])(objek, *isi)

    ole32 = ctypes.OleDLL('ole32')
    daftar, speaker, klien, perekam = (c_void_p() for _ in range(4))
    ole32.CoInitializeEx(None, 0)
    try:
        ole32.CoCreateInstance(nomor('BCDE0395-E52F-467C-8E3D-C4579291692E'), None, 23,
                               nomor('A95664D2-9614-4F35-A746-DE8DB63617E6'), byref(daftar))      # IMMDeviceEnumerator
        panggil(daftar, 4, (c_int, c_int, c_void_p), 0, 0, byref(speaker))      # GetDefaultAudioEndpoint
        panggil(speaker, 3, (c_void_p, DWORD, c_void_p, c_void_p),              # Activate: IAudioClient
                nomor('1CB9AD4C-DBFA-4C32-B178-C2F568A703B2'), 23, None, byref(klien))
        # Initialize: dipakai bersama, 0x88020000: loopback dan ubah bentuknya dengan baik; penampung 0,2 detik
        panggil(klien, 3, (c_int, DWORD, c_longlong, c_longlong, c_void_p, c_void_p), 0, 0x88020000, 2_000_000, 0,
                byref(Bentuk(1, 1, LAJU, LAJU * 2, 2, 16, 0)), None)
        panggil(klien, 14, (c_void_p, c_void_p), nomor('C8ADBD64-E71E-48A0-A4DE-185C395CD317'), byref(perekam))    # GetService
        panggil(klien, 10, ())      # Start
        banyak, letak, tanda = UINT(), c_void_p(), DWORD()
        terakhir = time.monotonic()
        while True:
            time.sleep(0.02)
            potong = array.array('h')
            panggil(perekam, 5, (c_void_p,), byref(banyak))      # GetNextPacketSize
            while banyak.value:
                panggil(perekam, 3, (c_void_p,) * 5, byref(letak), byref(banyak), byref(tanda), None, None)     # GetBuffer
                # tanda 2: hening, isinya tidak berarti
                potong.frombytes(bytes(2 * banyak.value) if tanda.value & 2 else ctypes.string_at(letak, 2 * banyak.value))
                panggil(perekam, 4, (UINT,), banyak.value)       # ReleaseBuffer
                panggil(perekam, 5, (c_void_p,), byref(banyak))
            if potong:
                terakhir = time.monotonic()
                yield potong
            elif time.monotonic() - terakhir > 0.5:
                yield None
                if time.monotonic() - terakhir > 3:     # mungkin speaker utamanya diganti; mulai lagi dari awal
                    return
    finally:
        for objek in (perekam, klien, speaker, daftar):
            if objek:
                panggil(objek, 2, (), hasil=ctypes.c_ulong)     # Release
        ole32.CoUninitialize()
