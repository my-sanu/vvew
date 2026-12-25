
import os
import shutil
import cv2

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.uix.boxlayout import BoxLayout
from kivy.utils import platform


KV = """
Root:
    orientation: "vertical"
    padding: "8dp"
    spacing: "6dp"

    BoxLayout:
        size_hint_y: None
        height: "48dp"

        Label:
            text: "COLOUR EYE"
            bold: True
            font_size: "20sp"

    Button:
        text: "Choose an MP4 video"
        size_hint_y: None
        height: "50dp"
        on_release: app.choose_video()

    Label:
        id: status
        text: "Select a video to begin."
        size_hint_y: None
        height: "35dp"
        text_size: self.size
        halign: "center"
        valign: "middle"

    ScrollView:
        do_scroll_x: True
        do_scroll_y: True

        Label:
            id: output
            text: ""
            markup: True
            font_size: "8sp"
            size_hint: None, None
            size: self.texture_size
            text_size: None, None
            valign: "top"
            halign: "left"

    Button:
        text: "Stop playback"
        size_hint_y: None
        height: "45dp"
        on_release: app.stop_video()
"""


class Root(BoxLayout):
    pass


class ColourEyeApp(App):

    REQUEST_CODE = 4242

    def build(self):
        self.root = Builder.load_string(KV)

        self.cap = None
        self.event = None

        self.cols = 42
        self.chars = " .:-=+*#%@"
        self.fps = 15

        self.temp_path = os.path.join(
            self.user_data_dir,
            "selected_video.mp4"
        )

        self.picker_registered = False

        if platform == "android":
            self.register_picker_callback()

        return self.root

    def register_picker_callback(self):
        try:
            from android import activity

            activity.bind(
                on_activity_result=self.on_activity_result
            )

            self.picker_registered = True

        except Exception as e:
            self.set_status("Picker setup failed: " + str(e)[:100])

    def set_status(self, message):
        self.root.ids.status.text = message

    def choose_video(self):

        if platform != "android":
            self.set_status("Please run this app on Android.")
            return

        try:
            from jnius import autoclass

            PythonActivity = autoclass(
                "org.kivy.android.PythonActivity"
            )

            Intent = autoclass("android.content.Intent")

            intent = Intent(Intent.ACTION_OPEN_DOCUMENT)

            intent.addCategory(
                Intent.CATEGORY_OPENABLE
            )

            intent.setType("video/*")

            intent.addFlags(
                Intent.FLAG_GRANT_READ_URI_PERMISSION
            )

            self.set_status("Opening video picker...")

            PythonActivity.mActivity.startActivityForResult(
                intent,
                self.REQUEST_CODE
            )

        except Exception as e:
            self.set_status(
                "Picker error: " + str(e)[:100]
            )

    def on_activity_result(
        self,
        request_code,
        result_code,
        intent
    ):

        if request_code != self.REQUEST_CODE:
            return

        if intent is None or result_code != -1:
            self.set_status("Video selection cancelled.")
            return

        try:
            from jnius import autoclass

            PythonActivity = autoclass(
                "org.kivy.android.PythonActivity"
            )

            uri = intent.getData()

            resolver = (
                PythonActivity.mActivity.getContentResolver()
            )

            pfd = resolver.openFileDescriptor(uri, "r")

            if pfd is None:
                raise Exception("Cannot access selected video.")

            fd = os.dup(pfd.getFd())
            pfd.close()

            with os.fdopen(fd, "rb") as source:
                with open(self.temp_path, "wb") as destination:
                    shutil.copyfileobj(
                        source,
                        destination,
                        length=1024 * 1024
                    )

            self.start_video(self.temp_path)

        except Exception as e:
            self.set_status(
                "Video loading error: " + str(e)[:120]
            )

    def start_video(self, path):

        self.stop_video()

        self.set_status("Loading video...")

        self.cap = cv2.VideoCapture(path)

        if not self.cap.isOpened():
            self.cap.release()
            self.cap = None

            self.set_status(
                "Cannot open video. Try another MP4."
            )
            return

        video_fps = self.cap.get(
            cv2.CAP_PROP_FPS
        )

        if video_fps <= 0:
            video_fps = 24

        self.fps = max(
            10,
            min(24, video_fps)
        )

        self.set_status("Playing colourful ASCII video.")

        self.event = Clock.schedule_interval(
            self.next_frame,
            1.0 / self.fps
        )

    def next_frame(self, dt):

        if self.cap is None:
            return

        try:
            ok, frame = self.cap.read()

            if not ok:
                self.stop_video()

                self.set_status(
                    "Video finished. Select another video."
                )
                return

            height, width = frame.shape[:2]

            if width == 0 or height == 0:
                return

            rows = max(
                1,
                int(
                    self.cols *
                    height / width *
                    0.52
                )
            )

            small = cv2.resize(
                frame,
                (self.cols, rows),
                interpolation=cv2.INTER_AREA
            )

            gray = cv2.cvtColor(
                small,
                cv2.COLOR_BGR2GRAY
            )

            lines = []

            max_index = len(self.chars) - 1

            for y in range(rows):

                line = []

                for x in range(self.cols):

                    brightness = int(gray[y, x])

                    index = int(
                        brightness / 255 * max_index
                    )

                    char = self.chars[index]

                    if char == " ":
                        line.append(" ")
                        continue

                    b, g, r = map(
                        int,
                        small[y, x]
                    )

                    line.append(
                        f"[color=#{r:02x}{g:02x}{b:02x}]"
                        f"{char}[/color]"
                    )

                lines.append("".join(line))

            self.root.ids.output.text = "\n".join(lines)

        except Exception as e:
            self.stop_video()

            self.set_status(
                "Playback error: " + str(e)[:100]
            )

    def stop_video(self):

        if self.event is not None:
            self.event.cancel()
            self.event = None

        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def on_pause(self):
        self.stop_video()
        return True

    def on_resume(self):
        return True

    def on_stop(self):
        self.stop_video()


if __name__ == "__main__":
    ColourEyeApp().run()
