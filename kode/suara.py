"""Visualizer: tinggi batang dari suara yang sedang keluar dari komputer ini (Linux, lewat PulseAudio atau PipeWire).

Suaranya hanya diubah menjadi tinggi batang, lalu dibuang: tidak disimpan dan tidak dikirim ke mana pun. Yang dibaca
adalah keluaran speaker, bukan mikrofon, dan hanya selama batangnya perlu digambar.
"""
import array, cmath, math, os, select, subprocess, sys, threading, time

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
            try:
                self.dengar()
                jeda = 0
            except OSError as e:        # parec tidak ada
                print(tr('Visualizer tidak bisa membaca suara:'), e, file=sys.stderr)
                jeda = 60
            self.tinggi = []
            time.sleep(jeda)
            self.bangun.clear()

    def dengar(self):
        perekam = subprocess.Popen(
            ['parec', '--device=@DEFAULT_MONITOR@', '--format=s16le', f'--rate={LAJU}', '--channels=1',
             '--latency-msec=30', '--client-name=Susur', '--stream-name=visualizer'],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            pipa, sisa, contoh, puncak = perekam.stdout.fileno(), b'', array.array('h', bytes(2 * N)), 60.0
            tinggi = [0.0] * BANYAK
            while time.monotonic() - self.diminta < 1.5:
                if not select.select([pipa], [], [], 0.5)[0]:
                    self.tinggi = []
                    continue
                data = os.read(pipa, 1 << 16)
                if not data:
                    raise OSError(f'parec: {perekam.wait()}')
                sisa += data
                if len(sisa) < 2 * LANGKAH:
                    continue
                pas = len(sisa) & ~1
                contoh = (contoh + array.array('h', sisa[:pas]))[-N:]
                sisa = sisa[pas:]
                kini = pita(contoh)
                # menyesuaikan diri dengan keras pelannya lagu
                puncak = max(max(kini), puncak - 0.12, 50.0)
                tinggi = [max(min(1.0, max(0.0, 1 - (puncak - x) / RENTANG)), lama * 0.86)
                          for x, lama in zip(kini, tinggi)]
                self.tinggi = tinggi
        finally:
            perekam.kill()
            perekam.wait()
            perekam.stdout.close()
