"""Local desktop UI. All video processing stays on the user's computer."""
import os
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime
import cv2
from PIL import Image, ImageTk
from traffic.pipeline import Settings, run

ROOT = Path(__file__).resolve().parent

def enable_dpi_awareness():
    if os.name == 'nt':
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except OSError:
            pass

class Application:
    def __init__(self, window):
        self.window = window
        # Keep all actions visible on 1080p Windows displays with 150% scaling.
        self.window.tk.call('tk', 'scaling', 4 / 3)
        self.window.title('RoadFlow · 道路车辆双向计数系统')
        self.window.geometry('1180x790')
        self.window.minsize(950, 650)
        self.window.configure(bg='#101c2c')
        self.messages = queue.Queue(maxsize=3)
        self.stop_event = threading.Event()
        self.worker = None
        self.output = None
        self.raw_preview = None
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TFrame', background='#101c2c')
        style.configure('TLabel', background='#101c2c', foreground='#dce6ee', font=('Microsoft YaHei UI', 10))
        style.configure('Title.TLabel', font=('Microsoft YaHei UI', 24, 'bold'), foreground='#ffffff')
        style.configure('Metric.TLabel', font=('Microsoft YaHei UI', 17, 'bold'), foreground='#59dfc0')
        style.configure('TButton', font=('Microsoft YaHei UI', 10), padding=8)
        outer = ttk.Frame(window, padding=24)
        outer.pack(fill='both', expand=True)
        ttk.Label(outer, text='RoadFlow  /  道路车辆计数', style='Title.TLabel').pack(anchor='w')
        ttk.Label(outer, text='YOLOv5 检测  ·  轨迹跟踪  ·  双向跨线统计  ·  本地视频处理').pack(anchor='w', pady=(4, 18))
        body = ttk.Frame(outer)
        body.pack(fill='both', expand=True)
        controls = ttk.Frame(body, width=270)
        controls.pack(side='left', fill='y', padx=(0, 22))
        controls.pack_propagate(False)
        self.source = tk.StringVar(value=str(ROOT / 'data/vehicles.mp4'))
        ttk.Label(controls, text='01  选择交通视频').pack(anchor='w')
        ttk.Entry(controls, textvariable=self.source).pack(fill='x', pady=8)
        self.choose_button = ttk.Button(controls, text='浏览视频…', command=self.choose)
        self.choose_button.pack(fill='x')
        ttk.Label(controls, text='02  计数线高度（画面百分比）').pack(anchor='w', pady=(25, 4))
        self.line = tk.DoubleVar(value=60)
        ttk.Scale(controls, from_=15, to=90, variable=self.line, command=self.preview).pack(fill='x')
        self.line_label = ttk.Label(controls, text='60% · 黄线两侧分别统计')
        self.line_label.pack(anchor='w', pady=5)
        ttk.Label(controls, text='检测置信度').pack(anchor='w', pady=(15, 4))
        self.confidence = tk.DoubleVar(value=.30)
        ttk.Spinbox(controls, from_=.1, to=.9, increment=.05, textvariable=self.confidence).pack(fill='x')
        ttk.Label(controls, text='处理设备').pack(anchor='w', pady=(15, 4))
        self.device = tk.StringVar(value='auto')
        ttk.Combobox(controls, textvariable=self.device, values=['auto', 'cpu', '0'], state='readonly').pack(fill='x')
        ttk.Label(controls, text='最多处理帧数（0 = 全部）').pack(anchor='w', pady=(15, 4))
        self.max_frames = tk.IntVar(value=0)
        ttk.Spinbox(controls, from_=0, to=100000, increment=100, textvariable=self.max_frames).pack(fill='x')
        self.start_button = ttk.Button(controls, text='开始分析', command=self.start)
        self.start_button.pack(fill='x', pady=(25, 8))
        self.stop_button = ttk.Button(controls, text='停止并保存已处理结果', command=self.stop_event.set, state='disabled')
        self.stop_button.pack(fill='x')
        self.open_button = ttk.Button(controls, text='打开输出文件夹', command=self.open_output, state='disabled')
        self.open_button.pack(fill='x', pady=8)
        ttk.Label(controls, text='输出：标注视频 / 逐车 CSV / 汇总\n计数依据：车辆框底边中心跨越黄线\n同一 ID 每个方向最多计数一次', wraplength=265).pack(anchor='w', pady=12)
        view = ttk.Frame(body)
        view.pack(side='left', fill='both', expand=True)
        self.metrics = ttk.Label(view, text='向下  0     向上  0     总计  0', style='Metric.TLabel')
        self.metrics.pack(anchor='w', pady=(0, 12))
        self.canvas = tk.Label(view, bg='#07111d', text='请选择视频', fg='#94a3b8')
        self.canvas.pack(fill='both', expand=True)
        self.progress = ttk.Progressbar(view, maximum=100)
        self.progress.pack(fill='x', pady=(15, 8))
        self.status = ttk.Label(view, text='就绪。先预览计数线，再开始分析。', wraplength=740)
        self.status.pack(anchor='w')
        window.protocol('WM_DELETE_WINDOW', self.close)
        window.after(100, self.poll)
        window.after(200, self.load_preview)

    def choose(self):
        chosen = filedialog.askopenfilename(filetypes=[('视频', '*.mp4 *.avi *.mov *.mkv'), ('所有文件', '*.*')])
        if chosen:
            self.source.set(chosen)
            self.load_preview()

    def load_preview(self):
        capture = cv2.VideoCapture(self.source.get())
        ok, frame = capture.read()
        capture.release()
        if ok:
            self.raw_preview = frame
            self.preview()

    def preview(self, *_):
        if hasattr(self, 'line_label'):
            self.line_label.config(text=f'{self.line.get():.0f}% · 黄线两侧分别统计')
        if self.raw_preview is None or (self.worker and self.worker.is_alive()):
            return
        frame = self.raw_preview.copy()
        h, w = frame.shape[:2]
        y = int(h * self.line.get() / 100)
        cv2.line(frame, (int(.05 * w), y), (int(.95 * w), y), (0, 235, 255), 4)
        self.show_frame(frame)

    def show_frame(self, frame):
        image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        image.thumbnail((max(600, self.canvas.winfo_width()), max(350, self.canvas.winfo_height())))
        self.photo = ImageTk.PhotoImage(image)
        self.canvas.config(image=self.photo, text='')

    def enqueue(self, item):
        try:
            self.messages.put_nowait(item)
        except queue.Full:
            self.messages.get_nowait()
            self.messages.put_nowait(item)

    def start(self):
        try:
            output = ROOT / 'runs' / datetime.now().strftime('gui_%Y%m%d_%H%M%S_%f')
            settings = Settings(source=self.source.get(), output=str(output), line_y=self.line.get() / 100,
                                confidence=self.confidence.get(), device=self.device.get(), max_frames=self.max_frames.get())
            from traffic.pipeline import validate
            validate(settings)
        except (ValueError, tk.TclError) as error:
            messagebox.showerror('参数错误', str(error))
            return
        self.output = output
        self.stop_event.clear()
        self.start_button.config(state='disabled')
        self.choose_button.config(state='disabled')
        self.stop_button.config(state='normal')
        self.open_button.config(state='disabled')
        self.progress['value'] = 0
        self.status.config(text='正在加载模型，首次运行需要稍候…')
        def work():
            try:
                result = run(settings, lambda frame, current, total, counts: self.enqueue(('progress', frame, current, total, counts)), self.stop_event)
                self.enqueue(('done', result))
            except Exception as error:
                self.enqueue(('error', str(error)))
        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def poll(self):
        try:
            while True:
                item = self.messages.get_nowait()
                if item[0] == 'progress':
                    _, frame, current, total, counts = item
                    self.show_frame(frame)
                    self.progress['value'] = 100 * current / total
                    up, down = counts.get('up', 0), counts.get('down', 0)
                    self.metrics.config(text=f'向下  {down}     向上  {up}     总计  {up + down}')
                    self.status.config(text=f'正在分析：{current} / {total} 帧')
                else:
                    self.start_button.config(state='normal')
                    self.choose_button.config(state='normal')
                    self.stop_button.config(state='disabled')
                    if item[0] == 'done':
                        result = item[1]
                        self.open_button.config(state='normal')
                        self.metrics.config(text=f"向下  {result['down']}     向上  {result['up']}     总计  {result['total']}")
                        state = '完成' if result['status'] == 'complete' else '已停止并保存部分结果'
                        self.status.config(text=f"{state} · {result['processing_fps']:.1f} FPS · {self.output.name}")
                    else:
                        self.status.config(text='运行失败：' + item[1])
                        messagebox.showerror('运行失败', item[1])
        except queue.Empty:
            pass
        self.window.after(100, self.poll)

    def open_output(self):
        if self.output:
            os.startfile(str(self.output))

    def close(self):
        if self.worker and self.worker.is_alive():
            self.stop_event.set()
            self.status.config(text='正在停止并保存，请等待完成后关闭窗口。')
            return
        self.window.destroy()

if __name__ == '__main__':
    enable_dpi_awareness()
    root = tk.Tk()
    Application(root)
    root.mainloop()
