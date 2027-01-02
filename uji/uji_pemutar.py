"""Pemutar tiruan untuk uji di Windows: melapor ke SMTC seperti pemutar musik sungguhan. Argumen: nama pemutar, judul lagu."""
import ctypes, datetime, sys, time
nama, judul = sys.argv[1:] or ('Uji.Pemutar', 'Uji')
ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(nama)
from winrt.windows.media import MediaPlaybackStatus, MediaPlaybackType, SystemMediaTransportControlsTimelineProperties
from winrt.windows.media.playback import MediaPlayer

pemutar = MediaPlayer()
pemutar.command_manager.is_enabled = False
s = pemutar.system_media_transport_controls
s.is_enabled = s.is_play_enabled = s.is_pause_enabled = s.is_next_enabled = s.is_previous_enabled = True


def tombol(_, e):
    print('tombol', e.button, flush=True)
    s.playback_status = (MediaPlaybackStatus.PAUSED if s.playback_status == MediaPlaybackStatus.PLAYING
                         else MediaPlaybackStatus.PLAYING)


def pindah(_, e):
    global awal
    awal = time.time() - e.requested_playback_position.total_seconds()
    print('posisi', e.requested_playback_position.total_seconds(), flush=True)


s.add_button_pressed(tombol)
s.add_playback_position_change_requested(pindah)
u = s.display_updater
u.type = MediaPlaybackType.MUSIC
u.music_properties.title, u.music_properties.artist = judul, 'Tes'
u.update()
s.playback_status = MediaPlaybackStatus.PLAYING
awal = time.time()
print('mulai', flush=True)
while True:
    t = SystemMediaTransportControlsTimelineProperties()
    t.start_time = t.min_seek_time = datetime.timedelta()
    t.end_time = t.max_seek_time = datetime.timedelta(seconds=180)
    t.position = datetime.timedelta(seconds=(time.time() - awal) % 180)
    s.update_timeline_properties(t)
    time.sleep(4)
