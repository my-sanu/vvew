import os, shutil, threading
import cv2
from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.utils import platform

KV = """
<Root>:
    orientation: "vertical"
    padding: "10dp"
    spacing: "8dp"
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
        height: "52dp"
        on_release: app.choose_video()
    Label:
        id: status
        text: "Select a video to begin."
        size_hint_y: None
        height: "32dp"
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
            font_name: "RobotoMono-Regular"
            font_size: "7sp"
            size_hint: None, None
            size: self.texture_size
            text_size: None, None
            valign: "top"
            halign: "left"
    Button:
        text: "Stop playback"
        size_hint_y: None
        height: "46dp"
        on_release: app.stop_video()
"""

class Root(BoxLayout):
    pass

class ColourEyeApp(App):
    def build(self):
        self.root = Builder.load_string(KV)
        self.cap = None
        self.event = None
        self.fps = 24
        self.cols = 48
        self.chars = " .:-=+*#%@"
        self.temp_path = os.path.join(self.user_data_dir, "selected_video.mp4")
        return self.root

    def choose_video(self):
        if platform != "android":
            self.root.ids.status.text = "Run this app on Android to use the video picker."
            return
        try:
            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')
            intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
            intent.addCategory(Intent.CATEGORY_OPENABLE)
            intent.setType("video/mp4")
            PythonActivity.mActivity.startActivityForResult(intent, 4242)
            # Register a result callback through the activity's singleTop intent is
            # not reliable across all Kivy versions; use the Android file chooser below.
            from android import activity
            activity.bind(on_activity_result=self.on_activity_result)
            self.root.ids.status.text = "Choose an MP4 from the Android picker."
        except Exception as e:
            self.root.ids.status.text = "Picker error: " + str(e)[:100]

    def on_activity_result(self, request_code, result_code, intent):
        if request_code != 4242 or intent is None:
            return
        try:
            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            uri = intent.getData()
            resolver = PythonActivity.mActivity.getContentResolver()
            stream = resolver.openInputStream(uri)
            out = open(self.temp_path, "wb")
            buf = bytearray(1024 * 128)
            ByteArray = autoclass('java.lang.reflect.Array')
            # Read the Java InputStream safely into Python bytes.
            while True:
                b = stream.read()
                if b == -1:
                    break
                out.write(bytes([b]))
            out.close()
            stream.close()
            self.start_video(self.temp_path)
        except Exception as e:
            self.root.ids.status.text = "Could not read video: " + str(e)[:100]

    def start_video(self, path):
        self.stop_video()
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            self.root.ids.status.text = "Cannot open this video. Try another MP4."
            return
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.fps = max(10, min(30, fps if fps > 0 else 24))
        self.event = Clock.schedule_interval(self.next_frame, 1.0 / self.fps)
        self.root.ids.status.text = "Playing ASCII video."

    def next_frame(self, dt):
        if self.cap is None:
            return
        ok, frame = self.cap.read()
        if not ok:
            self.stop_video()
            self.root.ids.status.text = "Video finished. Choose another video to replay."
            return
        h, w = frame.shape[:2]
        rows = max(1, int(self.cols * h / w * 0.52))
        small = cv2.resize(frame, (self.cols, rows), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        lines = []
        max_index = len(self.chars) - 1
        for y in range(rows):
            line = []
            for x in range(self.cols):
                idx = int(gray[y, x] / 255 * max_index)
                ch = self.chars[idx]
                if ch == " ":
                    line.append(" ")
                else:
                    b, g, r = [int(v) for v in small[y, x]]
                    line.append(f"[color=#{r:02x}{g:02x}{b:02x}]{ch}[/color]")
            lines.append("".join(line))
        self.root.ids.output.text = "\n".join(lines)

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

    def on_stop(self):
        self.stop_video()

if __name__ == "__main__":
    ColourEyeApp().run()
