
import os
import re
import json
import threading
import urllib.request
import urllib.parse

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView

Window.clearcolor = (0.07, 0.07, 0.07, 1)

GREEN = (0.12, 0.85, 0.35, 1)
WHITE = (1, 1, 1, 1)
GRAY = (0.65, 0.65, 0.65, 1)
CARD = (0.14, 0.14, 0.14, 1)
RED = (0.9, 0.2, 0.2, 1)


class MelodyPlayer(App):

    def build(self):
        self.title = "Melody Player"

        self.library = []
        self.favorites = []

        self.player = None
        self.current_song = None
        self.busy = False
        self.paused = False

        self.music_dir = os.path.join(
            self.user_data_dir, "Music"
        )

        self.art_dir = os.path.join(
            self.user_data_dir, "Artwork"
        )

        os.makedirs(self.music_dir, exist_ok=True)
        os.makedirs(self.art_dir, exist_ok=True)

        self.library_file = os.path.join(
            self.user_data_dir, "library.json"
        )

        self.favorites_file = os.path.join(
            self.user_data_dir, "favorites.json"
        )

        self.load_library()
        self.load_favorites()

        self.root = BoxLayout(
            orientation="vertical",
            padding=dp(10),
            spacing=dp(8)
        )

        self.content = BoxLayout(
            orientation="vertical",
            spacing=dp(8)
        )

        self.root.add_widget(self.content)

        self.create_player()
        self.create_navigation()
        self.show_home()

        return self.root

    # HELPERS

    def get_font(self):
        fonts = [
            "/system/fonts/NotoSansCJK-Regular.ttc",
            "/system/fonts/NotoSansJP-Regular.otf",
            "/system/fonts/DroidSansFallback.ttf"
        ]

        for font in fonts:
            if os.path.exists(font):
                return font

        return None

    def label(self, text, size=15, color=WHITE,
              height=40, bold=False):

        settings = {
            "text": str(text),
            "markup": False,
            "font_size": sp(size),
            "color": color,
            "bold": bold,
            "size_hint_y": None,
            "height": dp(height),
            "halign": "left",
            "valign": "middle"
        }

        font = self.get_font()

        if font:
            settings["font_name"] = font

        lbl = Label(**settings)

        lbl.bind(
            size=lambda obj, value:
            setattr(obj, "text_size", value)
        )

        return lbl

    def button(self, text, callback,
               color=GREEN,
               text_color=(0, 0, 0, 1),
               height=42):

        settings = {
            "text": text,
            "size_hint_y": None,
            "height": dp(height),
            "background_normal": "",
            "background_color": color,
            "color": text_color,
            "bold": True,
            "font_size": sp(12)
        }

        font = self.get_font()

        if font:
            settings["font_name"] = font

        btn = Button(**settings)
        btn.bind(on_press=callback)

        return btn

    def clear(self):
        self.content.clear_widgets()

    def set_status(self, message):
        self.status_label.text = message

    def make_scroll(self):
        scroll = ScrollView()

        self.song_list = BoxLayout(
            orientation="vertical",
            spacing=dp(9),
            size_hint_y=None,
            padding=dp(3)
        )

        self.song_list.bind(
            minimum_height=
            self.song_list.setter("height")
        )

        scroll.add_widget(self.song_list)
        self.content.add_widget(scroll)

    def safe_name(self, name):
        name = re.sub(
            r'[\\/:*?"<>|]',
            "_",
            str(name)
        )
        return name[:100]

    # DATA STORAGE

    def load_library(self):
        try:
            with open(self.library_file, "r") as f:
                self.library = json.load(f)

            if not isinstance(self.library, list):
                self.library = []

        except Exception:
            self.library = []

    def save_library(self):
        with open(self.library_file, "w") as f:
            json.dump(self.library, f, indent=2)

    def load_favorites(self):
        try:
            with open(self.favorites_file, "r") as f:
                self.favorites = json.load(f)

            if not isinstance(self.favorites, list):
                self.favorites = []

        except Exception:
            self.favorites = []

    def save_favorites(self):
        with open(self.favorites_file, "w") as f:
            json.dump(self.favorites, f, indent=2)

    # SONG INFORMATION

    def make_song(self, title, artist, preview,
                  artwork="", track_id=None):

        return {
            "title": title,
            "artist": artist,
            "preview": preview,
            "artwork": artwork,
            "track_id": str(track_id or
                            (title + artist))
        }

    def is_favorite(self, song):
        return any(
            item.get("track_id") == song.get("track_id")
            for item in self.favorites
        )

    # HOME

    def show_home(self, instance=None):
        self.clear()

        self.content.add_widget(
            self.label("Good evening", 27, WHITE, 55, True)
        )

        self.content.add_widget(
            self.label(
                "Made for your listening mood",
                14, GRAY
            )
        )

        self.content.add_widget(
            self.button("SEARCH MUSIC", self.show_search)
        )

        self.content.add_widget(
            self.label("Your collection", 21, WHITE, 45, True)
        )

        self.make_scroll()

        self.add_home_card(
            "❤️ My Favorites",
            str(len(self.favorites)) + " favorite songs",
            self.show_favorites
        )

        self.add_home_card(
            "📥 Downloaded Music",
            str(len(self.library)) + " saved previews",
            self.show_library
        )

        self.add_home_card(
            "🔎 Discover Music",
            "Find your favorite artists",
            self.show_search
        )

    def add_home_card(self, title, subtitle, callback):
        card = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(3),
            size_hint_y=None,
            height=dp(82)
        )

        card.add_widget(
            self.label(title, 16, WHITE, 30, True)
        )

        card.add_widget(
            self.label(subtitle, 12, GRAY, 25)
        )

        card.bind(
            on_touch_down=lambda obj, touch:
            callback() if obj.collide_point(
                *touch.pos
            ) else False
        )

        self.song_list.add_widget(card)

    # SEARCH

    def show_search(self, instance=None):
        self.clear()

        self.content.add_widget(
            self.label("Search music", 25, WHITE, 50, True)
        )

        self.search_input = TextInput(
            hint_text="Song or artist name...",
            multiline=False,
            size_hint_y=None,
            height=dp(50),
            background_color=CARD,
            foreground_color=WHITE,
            hint_text_color=GRAY,
            cursor_color=GREEN,
            padding=dp(12)
        )

        self.content.add_widget(self.search_input)

        self.content.add_widget(
            self.button("SEARCH", self.search_music)
        )

        self.make_scroll()

        self.add_card(
            "Discover music",
            "Search for your favorite artists."
        )

    def add_card(self, title, subtitle):
        card = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(3),
            size_hint_y=None,
            height=dp(78)
        )

        card.add_widget(
            self.label(title, 16, WHITE, 30, True)
        )

        card.add_widget(
            self.label(subtitle, 12, GRAY, 25)
        )

        self.song_list.add_widget(card)

    def search_music(self, instance):
        query = self.search_input.text.strip()

        if not query:
            self.set_status("Enter a song or artist.")
            return

        self.song_list.clear_widgets()
        self.set_status("Searching...")

        threading.Thread(
            target=self.fetch_songs,
            args=(query,),
            daemon=True
        ).start()

    def fetch_songs(self, query):
        try:
            params = urllib.parse.urlencode({
                "term": query,
                "entity": "song",
                "limit": 25
            })

            url = (
                "https://itunes.apple.com/search?"
                + params
            )

            request = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urllib.request.urlopen(
                request, timeout=20
            ) as response:
                data = json.loads(response.read())

            songs = data.get("results", [])

            Clock.schedule_once(
                lambda dt: self.display_songs(songs)
            )

        except Exception as error:
            Clock.schedule_once(
                lambda dt, msg=str(error):
                self.search_error(msg)
            )

    def search_error(self, error):
        self.set_status("Search failed. Check internet.")
        print("Search error:", error)

    # DISPLAY SEARCH RESULTS

    def display_songs(self, songs):
        self.song_list.clear_widgets()

        if not songs:
            self.set_status("No songs found.")
            return

        self.set_status(
            str(len(songs)) + " results found"
        )

        for result in songs:

            title = result.get("trackName", "Unknown")
            artist = result.get("artistName", "Unknown")
            artwork = result.get("artworkUrl100", "")
            preview = result.get("previewUrl", "")
            track_id = result.get("trackId", title + artist)

            song = self.make_song(
                title, artist, preview,
                artwork, track_id
            )

            card = BoxLayout(
                orientation="horizontal",
                spacing=dp(8),
                padding=dp(5),
                size_hint_y=None,
                height=dp(115)
            )

            cover = Image(
                size_hint_x=None,
                width=dp(82),
                allow_stretch=True,
                keep_ratio=True
            )

            card.add_widget(cover)

            if artwork:
                threading.Thread(
                    target=self.fetch_artwork,
                    args=(artwork, cover, title),
                    daemon=True
                ).start()

            details = BoxLayout(
                orientation="vertical",
                spacing=dp(3)
            )

            details.add_widget(
                self.label(title, 14, WHITE, 30, True)
            )

            details.add_widget(
                self.label(artist, 12, GRAY, 22)
            )

            controls = BoxLayout(
                spacing=dp(4),
                size_hint_y=None,
                height=dp(38)
            )

            play = self.button(
                "PLAY",
                lambda btn, s=song:
                self.play_preview(
                    s["preview"], s["title"]
                ),
                height=38
            )

            save = self.button(
                "SAVE",
                lambda btn, s=song:
                self.download_preview(
                    s["preview"],
                    s["title"],
                    s["artist"]
                ),
                color=CARD,
                text_color=WHITE,
                height=38
            )

            heart = self.button(
                "♥" if self.is_favorite(song) else "♡",
                lambda btn, s=song:
                self.toggle_favorite(s),
                color=CARD,
                text_color=RED,
                height=38
            )

            play.disabled = not bool(preview)
            save.disabled = not bool(preview)

            controls.add_widget(play)
            controls.add_widget(save)
            controls.add_widget(heart)

            details.add_widget(controls)
            card.add_widget(details)

            self.song_list.add_widget(card)

    # FAVORITES

    def toggle_favorite(self, song):
        if self.is_favorite(song):

            self.favorites = [
                item for item in self.favorites
                if item.get("track_id") != song.get("track_id")
            ]

            self.set_status("Removed from Favorites.")

        else:
            if not song.get("preview"):
                self.set_status("Preview unavailable.")
                return

            self.favorites.append(song)
            self.set_status("Added to Favorites! ❤️")

        self.save_favorites()

    def show_favorites(self, instance=None):
        self.clear()

        self.content.add_widget(
            self.label("❤️ My Favorites", 25, WHITE, 50, True)
        )

        self.make_scroll()

        if not self.favorites:
            self.add_card(
                "No favorites yet",
                "Add songs using the heart button."
            )
            return

        for song in list(self.favorites):
            self.add_song_card(
                song,
                favorite=True
            )

    # LIBRARY

    def show_library(self, instance=None):
        self.clear()

        self.content.add_widget(
            self.label("📥 Your Downloads", 25, WHITE, 50, True)
        )

        self.make_scroll()

        if not self.library:
            self.add_card(
                "Your library is empty",
                "Save previews from Search."
            )
            return

        for song in list(self.library):
            self.add_song_card(song)

    def add_song_card(self, song, favorite=False):
        card = BoxLayout(
            orientation="horizontal",
            padding=dp(8),
            spacing=dp(7),
            size_hint_y=None,
            height=dp(85)
        )

        details = BoxLayout(
            orientation="vertical"
        )

        details.add_widget(
            self.label(
                song.get("title", "Unknown"),
                14, WHITE, 30, True
            )
        )

        details.add_widget(
            self.label(
                song.get("artist", "Unknown"),
                12, GRAY, 25
            )
        )

        play = self.button(
            "PLAY",
            lambda btn, s=song:
            self.play_local(s) if s.get("path")
            else self.play_preview(
                s.get("preview", ""),
                s.get("title", "Unknown")
            ),
            height=40
        )

        play.size_hint_x = None
        play.width = dp(70)

        delete = self.button(
            "REMOVE",
            lambda btn, s=song, fav=favorite:
            self.remove_song(s, fav),
            color=CARD,
            text_color=WHITE,
            height=40
        )

        delete.size_hint_x = None
        delete.width = dp(78)

        card.add_widget(details)
        card.add_widget(play)
        card.add_widget(delete)

        self.song_list.add_widget(card)

    def remove_song(self, song, favorite=False):
        if favorite:
            self.favorites = [
                item for item in self.favorites
                if item.get("track_id") != song.get("track_id")
            ]

            self.save_favorites()
            self.set_status("Removed from Favorites.")
            self.show_favorites()

        else:
            path = song.get("path", "")

            self.library = [
                item for item in self.library
                if item.get("path") != path
            ]

            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except Exception as error:
                    print("Delete error:", error)

            self.save_library()
            self.set_status("Preview deleted.")
            self.show_library()

    # ARTWORK

    def fetch_artwork(self, url, widget, title):
        try:
            safe_name = self.safe_name(title)

            path = os.path.join(
                self.art_dir,
                safe_name + ".jpg"
            )

            if not os.path.exists(path):
                request = urllib.request.Request(
                    url,
                    headers={"User-Agent": "Mozilla/5.0"}
                )

                with urllib.request.urlopen(
                    request, timeout=20
                ) as response:
                    image_data = response.read()

                with open(path, "wb") as f:
                    f.write(image_data)

            Clock.schedule_once(
                lambda dt, w=widget, p=path:
                self.set_cover(w, p)
            )

        except Exception as error:
            print("Artwork error:", error)

    def set_cover(self, widget, path):
        try:
            if os.path.exists(path):
                widget.source = path
                widget.reload()
        except Exception as error:
            print("Image error:", error)

    # ONLINE PLAYBACK

    def play_preview(self, url, title):
        if not url:
            self.set_status("Preview unavailable.")
            return

        self.set_status("Loading " + title + "...")

        threading.Thread(
            target=self.preview_worker,
            args=(url, title),
            daemon=True
        ).start()

    def preview_worker(self, url, title):
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urllib.request.urlopen(
                request, timeout=30
            ) as response:
                audio = response.read()

            path = os.path.join(
                self.music_dir,
                "temporary_preview.m4a"
            )

            with open(path, "wb") as f:
                f.write(audio)

            Clock.schedule_once(
                lambda dt, p=path, n=title:
                self.play_file(p, n)
            )

        except Exception as error:
            Clock.schedule_once(
                lambda dt, msg=str(error):
                self.play_error(msg)
            )

    # DOWNLOAD PREVIEWS

    def download_preview(self, url, title, artist):
        if not url:
            self.set_status("Preview unavailable.")
            return

        if self.busy:
            self.set_status("Another save is in progress.")
            return

        self.busy = True
        self.set_status("Saving preview...")

        threading.Thread(
            target=self.download_worker,
            args=(url, title, artist),
            daemon=True
        ).start()

    def download_worker(self, url, title, artist):
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urllib.request.urlopen(
                request, timeout=30
            ) as response:
                audio = response.read()

            filename = self.safe_name(
                title + " - " + artist
            )

            path = os.path.join(
                self.music_dir,
                filename + ".m4a"
            )

            with open(path, "wb") as f:
                f.write(audio)

            entry = {
                "title": title,
                "artist": artist,
                "path": path
            }

            Clock.schedule_once(
                lambda dt, item=entry:
                self.finish_download(item)
            )

        except Exception as error:
            Clock.schedule_once(
                lambda dt, msg=str(error):
                self.download_failed(msg)
            )

    def finish_download(self, entry):
        self.library = [
            song for song in self.library
            if song.get("path") != entry["path"]
        ]

        self.library.append(entry)
        self.save_library()

        self.busy = False
        self.set_status("Preview saved to My Library!")

    def download_failed(self, error):
        self.busy = False
        self.set_status("Save failed.")
        print("Download error:", error)

    # LOCAL PLAYBACK

    def play_local(self, song):
        path = song.get("path", "")

        if not os.path.exists(path):
            self.set_status("Audio file not found.")
            return

        self.play_file(path, song.get("title", "Unknown"))

    # ANDROID MEDIA PLAYER

    def play_file(self, path, title):
        try:
            self.stop_player()

            from jnius import autoclass

            MediaPlayer = autoclass(
                "android.media.MediaPlayer"
            )

            self.player = MediaPlayer()
            self.player.setDataSource(path)
            self.player.prepare()
            self.player.start()

            self.current_song = title
            self.paused = False

            self.song_label.text = title
            self.play_pause_button.text = "PAUSE"

            self.set_status("Now playing: " + title)

        except Exception as error:
            self.stop_player()
            self.play_error(str(error))

    def play_error(self, error):
        self.set_status("Playback failed.")
        print("Playback error:", error)

    def stop_player(self):
        if self.player:
            try:
                self.player.stop()
            except Exception:
                pass

            try:
                self.player.release()
            except Exception:
                pass

            self.player = None

        self.current_song = None
        self.paused = False

    # PLAY / PAUSE

    def toggle_play_pause(self, instance=None):
        if not self.player:
            self.set_status("Choose a song first.")
            return

        try:
            if self.paused:
                self.player.start()
                self.paused = False

                self.play_pause_button.text = "PAUSE"
                self.set_status("Playing")

            else:
                self.player.pause()
                self.paused = True

                self.play_pause_button.text = "PLAY"
                self.set_status("Paused")

        except Exception as error:
            self.play_error(str(error))

    # STOP

    def stop_music(self, instance):
        self.stop_player()

        self.song_label.text = "Nothing playing"
        self.play_pause_button.text = "PLAY"

        self.set_status("Playback stopped.")

    # MINI PLAYER

    def create_player(self):
        player = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(83),
            padding=dp(7),
            spacing=dp(3)
        )

        self.song_label = self.label(
            "Nothing playing", 14, WHITE, 28, True
        )

        self.status_label = self.label(
            "Welcome to Melody Player", 11, GRAY, 22
        )

        controls = BoxLayout(
            spacing=dp(5),
            size_hint_y=None,
            height=dp(35)
        )

        self.play_pause_button = self.button(
            "PLAY",
            self.toggle_play_pause,
            height=35
        )

        stop = self.button(
            "STOP",
            self.stop_music,
            color=CARD,
            text_color=WHITE,
            height=35
        )

        controls.add_widget(self.play_pause_button)
        controls.add_widget(self.status_label)
        controls.add_widget(stop)

        player.add_widget(self.song_label)
        player.add_widget(controls)

        self.root.add_widget(player)

    # NAVIGATION

    def create_navigation(self):
        nav = BoxLayout(
            size_hint_y=None,
            height=dp(52),
            spacing=dp(5)
        )

        for name, callback in [
            ("HOME", self.show_home),
            ("SEARCH", self.show_search),
            ("FAVORITES", self.show_favorites),
            ("LIBRARY", self.show_library)
        ]:

            btn = Button(
                text=name,
                background_normal="",
                background_color=CARD,
                color=WHITE,
                font_size=sp(10)
            )

            btn.bind(on_press=callback)
            nav.add_widget(btn)

        self.root.add_widget(nav)

    # CLEANUP

    def on_stop(self):
        self.stop_player()


if __name__ == "__main__":
    MelodyPlayer().run()
    