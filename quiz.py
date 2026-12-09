"""quiz.py - شاشة الاختبار التفاعلي ونظام النجوم (المرحلة الثانية: حركة النجوم والاحتفال المتحرك)."""

import array
import io
import json
import math
import random
import sys
import threading
import tkinter as tk
import wave
from pathlib import Path

from PIL import Image, ImageOps, ImageTk

try:
    import winsound  # مدمجة في ويندوز، لا تحتاج تثبيت
except ImportError:
    winsound = None

# استخدمي نفس الخط المتفق عليه في الفريق (غيّريه هنا إذا كان لديكم خط آخر)
FONT = "Tahoma"

# الألوان
COLOR_BG = "#FFF3D6"
COLOR_TITLE = "#1F4E79"
COLOR_GOOD = "#1E8449"
COLOR_BAD = "#C0392B"
COLOR_STAR = "#E6A100"
COLOR_PURPLE = "#8E44AD"


# Relative artwork coordinates: question bounds, answer bounds, and star row (x, y, radius).
QUIZ_LAYOUTS = {
    "bani_quiz.png": (
        (.305, .368, .924, .495),
        ((.354, .523, .891, .614), (.354, .634, .891, .728), (.354, .748, .891, .842)),
        (.615, .291, .022),
    ),
    "noor_quiz.png": (
        (.272, .362, .900, .490),
        ((.345, .522, .861, .613), (.345, .633, .861, .728), (.345, .747, .861, .842)),
        (.586, .290, .021),
    ),
    "bandoq_quiz.png": (
        (.286, .360, .864, .487),
        ((.354, .519, .815, .612), (.354, .629, .815, .722), (.354, .744, .815, .837)),
        (.575, .287, .020),
    ),
}

DEFAULT_LAYOUT = (
    (.12, .10, .88, .28),
    ((.15, .35, .85, .50), (.15, .55, .85, .70), (.15, .75, .85, .90)),
    (.50, .055, .018),
)


class QuizScreen(tk.Frame):
    def __init__(self, parent, story, project_dir, on_back):
        super().__init__(parent, bg=COLOR_BG)
        self.story = story
        self.project_dir = Path(project_dir)
        self.on_back = on_back

        # قراءة الأسئلة من القاموس (بدون كتابتها ثابتة داخل الكود)
        self.questions = story.get("questions", [])
        self.total = len(self.questions)

        # متغيرات حالة الاختبار
        self.current_question_index = 0
        self.score = 0
        self.question_answered = False
        self.star_awarded = False

        self.result_frame = None
        self.after_ids = []
        self.bg_original = None
        self.bg_photo = None
        self._image_bounds = (0, 0, 1, 1)
        self._answers = []
        self._answer_regions = []

        path = self.project_dir / self.story.get("quiz_background", "")
        self._layout = DEFAULT_LAYOUT
        try:
            with Image.open(path) as image:
                self.bg_original = image.convert("RGB")
            self._layout = QUIZ_LAYOUTS.get(path.name.lower(), DEFAULT_LAYOUT)
        except (OSError, ValueError):
            pass

        self._build_layout()
        if self.total:
            self.restart_quiz(first_time=True)
        else:
            self.canvas.itemconfigure(self.question_item, text="لا توجد أسئلة لهذه القصة")

    def _build_layout(self):
        self.quiz_view = tk.Frame(self, bg=COLOR_BG)
        self.quiz_view.pack(fill="both", expand=True)
        top = tk.Frame(self.quiz_view, bg=COLOR_BG)
        top.pack(side="top", fill="x", padx=10)
        bottom = tk.Frame(self.quiz_view, bg=COLOR_BG)
        bottom.pack(side="bottom", fill="x", padx=10, pady=4)

        self.back_button = tk.Button(
            top, text="المكتبة", font=(FONT, 12, "bold"),
            bg=COLOR_PURPLE, fg="white", bd=0, padx=14, pady=4,
            command=self._back_to_library,
        )
        self.back_button.pack(side="left")
        self.counter_label = tk.Label(top, font=(FONT, 12, "bold"),
                                      bg=COLOR_BG, fg=COLOR_TITLE)
        self.counter_label.pack(side="right")

        # Keep the artwork viewport the same height after moving the stars onto it.
        tk.Frame(top, width=max(1, self.total * 42), height=42, bg=COLOR_BG).pack()

        self.message_label = tk.Label(bottom, font=(FONT, 12, "bold"), bg=COLOR_BG)
        self.message_label.pack(side="right")
        self.next_button = tk.Button(
            bottom, text="السؤال التالي", font=(FONT, 12, "bold"),
            bg="#AAB7B8", fg="white", bd=0, padx=12, pady=4,
            state="disabled", command=self.next_question,
        )

        bottom.config(height=self.next_button.winfo_reqheight())
        bottom.pack_propagate(False)

        self.canvas = tk.Canvas(self.quiz_view, bg=COLOR_BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.background_item = self.canvas.create_image(0, 0, anchor="nw")
        self.question_item = self.canvas.create_text(
            0, 0, fill=COLOR_TITLE, justify="center",
        )
        self._star_factors = [1.0] * self.total
        self.star_items = [
            self.canvas.create_polygon(
                self._star_points(i, 1.0), outline=COLOR_STAR, width=2,
                fill="", joinstyle="round",
            )
            for i in range(self.total)
        ]
        if self.bg_original is None:
            self.message_label.config(text="تعذر تحميل خلفية الاختبار", fg=COLOR_BAD)
        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<Button-1>", self._on_answer_click)
        self.canvas.bind("<Motion>", self._update_answer_cursor)
        self.canvas.bind("<Leave>", lambda event: self.canvas.config(cursor=""))

    def _on_resize(self, event):
        width, height = event.width, event.height
        if self.bg_original is not None:
            image = ImageOps.contain(
                self.bg_original, (max(2, width), max(2, height)),
                Image.Resampling.LANCZOS,
            )
            self.bg_photo = ImageTk.PhotoImage(image, master=self.canvas)
            self.canvas.itemconfigure(self.background_item, image=self.bg_photo)
            image_width, image_height = image.size
        else:
            image_width, image_height = width, height
        left = (width - image_width) // 2
        top = (height - image_height) // 2
        self._image_bounds = left, top, image_width, image_height
        self.canvas.coords(self.background_item, left, top)
        self._position_content()
        outline_width = min(2, max(1, min(image_width, image_height) // 130))
        for index, (item, factor) in enumerate(zip(self.star_items, self._star_factors)):
            self.canvas.itemconfigure(item, width=outline_width)
            self._set_star_factor(index, factor)

    def _canvas_bounds(self, bounds):
        x1, y1, x2, y2 = bounds
        left, top, width, height = self._image_bounds
        return left + x1 * width, top + y1 * height, left + x2 * width, top + y2 * height

    def _fit_text(self, item, bounds, max_size):
        x1, y1, x2, y2 = bounds
        width, height = x2 - x1, y2 - y1
        self.canvas.coords(item, (x1 + x2) / 2, (y1 + y2) / 2)
        wrap = max(1, int(width - min(width * .18, height * .66)))
        self.canvas.itemconfigure(item, width=wrap)
        size = max(1, min(max_size, int(height * .65)))
        while size:
            self.canvas.itemconfigure(item, state="normal", font=(FONT, -size, "bold"))
            box = self.canvas.bbox(item)
            if box is None or (box[2] - box[0] <= width and box[3] - box[1] <= height):
                return
            size -= 1
        self.canvas.itemconfigure(item, state="hidden")

    def _position_content(self):
        question_bounds, answer_bounds, _ = self._layout
        self._fit_text(self.question_item, self._canvas_bounds(question_bounds), 30)
        if self._answers and len(self._answers) != len(answer_bounds):
            left, top, right, _ = answer_bounds[0]
            bottom = answer_bounds[-1][3]
            row_height = (bottom - top) / len(self._answers)
            answer_bounds = [
                (left, top + i * row_height, right, top + (i + .90) * row_height)
                for i in range(len(self._answers))
            ]
        self._answer_regions = []
        for (option, item), bounds in zip(self._answers, answer_bounds):
            region = self._canvas_bounds(bounds)
            self._fit_text(item, region, 24)
            self._answer_regions.append((option, region))

    def _answer_at(self, x, y):
        if not self.question_answered:
            for option, (x1, y1, x2, y2) in self._answer_regions:
                if x1 <= x <= x2 and y1 <= y <= y2:
                    return option
        return None

    def _on_answer_click(self, event):
        option = self._answer_at(event.x, event.y)
        if option is not None:
            self.check_answer(option)
            self._update_answer_cursor(event)

    def _update_answer_cursor(self, event):
        cursor = "hand2" if self._answer_at(event.x, event.y) is not None else ""
        self.canvas.config(cursor=cursor)

    def show_question(self):
        question = self.questions[self.current_question_index]
        self.question_answered = False
        self.star_awarded = False
        self.canvas.config(cursor="")

        self.counter_label.config(
            text=f"السؤال {self.current_question_index + 1} من {self.total}")
        self.canvas.itemconfigure(self.question_item, text=question["question"])
        self.message_label.config(text="")
        self.canvas.delete("answer")
        self._answers = [
            (option, self.canvas.create_text(
                0, 0, text=option, fill=COLOR_TITLE, justify="center", tags=("answer",),
            ))
            for option in question["options"]
        ]
        self._position_content()

        self.next_button.config(state="disabled", bg="#AAB7B8")
        if self.current_question_index == self.total - 1:
            self.next_button.pack_forget()
        else:
            self.next_button.pack(side="left")
        self.update_stars()

    def check_answer(self, selected):
        if not self.total or self.question_answered:      # يمنع احتساب النجمة مرتين
            return

        question = self.questions[self.current_question_index]

        # إجابة خاطئة: لا خصم ولا انتقال
        if selected != question["answer"]:
            self.message_label.config(text="حاول مرة أخرى 💪", fg=COLOR_BAD)
            return

        # إجابة صحيحة: نجمة واحدة فقط لكل سؤال
        self.question_answered = True
        newly_awarded = False
        if not self.star_awarded:
            self.star_awarded = True
            self.score = min(self.score + 1, self.total)
            newly_awarded = True

        self.message_label.config(text="أحسنت! إجابة صحيحة 🌟", fg=COLOR_GOOD)
        for option, item in self._answers:
            if option == selected:
                self.canvas.itemconfigure(item, fill=COLOR_GOOD)
        self.update_stars()
        if newly_awarded:
            self.animate_star(self.score - 1)   # الحركة بعد الحساب وليست جزءاً منه

        # السؤال الأخير: النتيجة مباشرة، غير ذلك: تفعيل زر التالي
        if self.current_question_index == self.total - 1:
            self.show_result()
        else:
            self.next_button.config(state="normal", bg=COLOR_GOOD)

    # ------------------------------------------------------------------
    # النجوم
    # ------------------------------------------------------------------
    def _star_points(self, index, factor):
        """نقاط نجمة خماسية مركزها حسب رقمها، وحجمها × factor."""
        row_x, row_y, radius = self._layout[2]
        left, top, width, height = self._image_bounds
        base_radius = min(width, height) * min(radius, .13 / max(1, self.total))
        offset = (index - (self.total - 1) / 2) * base_radius * 4.9
        cx = left + row_x * width + offset
        cy = top + row_y * height
        outer = base_radius * 2 * factor
        inner = outer * 0.45
        points = []
        for k in range(10):
            radius = outer if k % 2 == 0 else inner
            angle = -math.pi / 2 + k * math.pi / 5
            points += [cx + radius * math.cos(angle), cy + radius * math.sin(angle)]
        return points

    def _set_star_factor(self, index, factor):
        self._star_factors[index] = factor
        self.canvas.coords(self.star_items[index], *self._star_points(index, factor))

    def update_stars(self):
        """تحديث الألوان فقط حسب النتيجة (بدون أي حركة)."""
        filled = min(self.score, self.total)
        for i, item in enumerate(self.star_items):
            self.canvas.itemconfig(item, fill=COLOR_STAR if i < filled else "")

    # ------------------------------------------------------------------
    # الحركة (منفصلة تماماً عن حساب النجوم)
    # ------------------------------------------------------------------
    def _schedule(self, ms, func):
        """after() مع حفظ المعرّف لإلغائه لاحقاً."""
        def run():
            if after_id in self.after_ids:
                self.after_ids.remove(after_id)
            if self.winfo_exists():
                func()
        after_id = self.after(ms, run)
        self.after_ids.append(after_id)
        return after_id

    def animate_star(self, index):
        """تكبير النجمة قليلاً ثم إعادتها لحجمها الطبيعي."""
        factors = [1.1, 1.25, 1.4, 1.25, 1.1, 1.0]

        def step(n=0):
            if index >= len(self.star_items):
                return
            self._set_star_factor(index, factors[n])
            if n + 1 < len(factors):
                self._schedule(40, lambda: step(n + 1))

        step()

    def animate_confetti(self):
        """نجوم وقصاصات تتساقط في شاشة النتيجة."""
        canvas = self.confetti_canvas
        colors = ["#E6A100", "#8E44AD", "#1E8449", "#C0392B", "#1F4E79"]
        pieces = []

        def spawn():
            w = max(canvas.winfo_width(), 200)
            x = random.randint(10, w - 10)
            item = canvas.create_text(
                x, -10, text=random.choice(["★", "✦", "●"]),
                fill=random.choice(colors), font=(FONT, random.randint(14, 26)))
            pieces.append([item, random.randint(3, 7), random.randint(-2, 2)])

        def tick():
            if self.result_frame is None or not canvas.winfo_exists():
                return
            if len(pieces) < 40 and random.random() < 0.6:
                spawn()
            h = max(canvas.winfo_height(), 200)
            for piece in pieces[:]:
                canvas.move(piece[0], piece[2], piece[1])
                if canvas.coords(piece[0])[1] > h + 20:
                    canvas.delete(piece[0])
                    pieces.remove(piece)
            self._schedule(40, tick)

        tick()

    # ------------------------------------------------------------------
    # التنقل
    # ------------------------------------------------------------------
    def next_question(self):
        # لا ننتقل إلا بعد الحل الصحيح
        if not self.question_answered or self.current_question_index >= self.total - 1:
            return
        self._cancel_pending()
        self.current_question_index += 1
        self.show_question()

    # ------------------------------------------------------------------
    # النتيجة والاحتفال الثابت
    # ------------------------------------------------------------------
    def show_result(self):
        self.quiz_view.pack_forget()

        self.result_frame = tk.Frame(self, bg=COLOR_BG)
        self.result_frame.pack(fill="both", expand=True)
        # طبقة الاحتفال المتحرك خلف المحتوى
        self.confetti_canvas = tk.Canvas(self.result_frame, bg=COLOR_BG,
                                         highlightthickness=0)
        self.confetti_canvas.place(x=0, y=0, relwidth=1, relheight=1)

        # صندوق داخلي يتمركز ويأخذ حجم محتواه فقط
        box = tk.Frame(self.result_frame, bg=COLOR_BG)
        box.place(relx=0.5, rely=0.5, anchor="center")

        lines = [
            ("🎉 مبروك يا بطل! 🎉", 28, "#8E44AD"),
            ("★ " * self.score, 44, "#E6A100"),
            (f"حصلت على {self.score} من {self.total} نجوم!", 22, "#1F4E79"),
            ("أجبت عن كل الأسئلة بنجاح", 16, "#1E8449"),
        ]
        for text, size, color in lines:
            tk.Label(box, text=text, font=(FONT, size, "bold"),
                     fg=color, bg=COLOR_BG).pack(pady=6)

        buttons = tk.Frame(box, bg=COLOR_BG)
        buttons.pack(pady=(14, 0))
        tk.Button(buttons, text="إعادة الاختبار", font=(FONT, 15, "bold"),
                  bg=COLOR_GOOD, fg="white", bd=0, padx=20, pady=6,
                  command=self.restart_quiz).pack(side="left", padx=10)
        tk.Button(buttons, text="العودة للمكتبة", font=(FONT, 15, "bold"),
                  bg=COLOR_PURPLE, fg="white", bd=0, padx=20, pady=6,
                  command=self._back_to_library).pack(side="left", padx=10)

        self.celebrate_sound()
        if self.score == self.total:      # الاحتفال المتحرك عند كل النجوم فقط
            self.animate_confetti()

    @staticmethod
    def _make_celebration_wav():
        """يصنع صوت احتفال (نغمات صاعدة + تصفيق) في الذاكرة بدون أي ملف خارجي."""
        rate = 22050
        total = int(rate * 2.6)
        samples = [0.0] * total

        # نغمات ناعمة: دو - مي - صول ثم وتر ختامي
        notes = [
            (0.00, 523.25, 0.30), (0.16, 659.25, 0.30), (0.32, 783.99, 0.30),
            (0.48, 1046.50, 1.20), (0.48, 783.99, 1.20), (0.48, 659.25, 1.20),
        ]
        for start, freq, dur in notes:
            first = int(start * rate)
            for i in range(int(dur * rate)):
                if first + i >= total:
                    break
                t = i / rate
                envelope = min(1.0, t * 80) * math.exp(-3.2 * t / dur)
                wave_value = (math.sin(2 * math.pi * freq * t)
                              + 0.35 * math.sin(4 * math.pi * freq * t)
                              + 0.15 * math.sin(6 * math.pi * freq * t))
                samples[first + i] += 0.16 * envelope * wave_value

        # تصفيق: ضوضاء متقطعة تزيد ثم تخفت
        clap_start, clap_end = int(0.45 * rate), int(2.5 * rate)
        for i in range(clap_start, clap_end):
            pos = (i - clap_start) / (clap_end - clap_start)
            envelope = min(1.0, pos * 6) * (1 - pos) ** 1.2
            burst = 1.0 if random.random() < 0.06 else 0.12
            samples[i] += random.uniform(-1, 1) * burst * 0.55 * envelope

        pcm = array.array("h", [int(max(-1.0, min(1.0, v)) * 30000) for v in samples])
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(pcm.tobytes())
        return buffer.getvalue()

    def celebrate_sound(self):
        """صوت احتفال عند إنهاء كل الأسئلة (في Thread حتى لا تتجمد الواجهة)."""
        if winsound is None:
            return

        def play():
            try:
                data = self._make_celebration_wav()
                winsound.PlaySound(data, winsound.SND_MEMORY)
            except Exception:
                pass

        threading.Thread(target=play, daemon=True).start()

    # ------------------------------------------------------------------
    # إعادة الاختبار
    # ------------------------------------------------------------------
    def restart_quiz(self, first_time=False):
        self._cancel_pending()

        if self.result_frame is not None:
            self.result_frame.destroy()
            self.result_frame = None

        self.current_question_index = 0
        self.score = 0
        self.question_answered = False
        self.star_awarded = False

        self.quiz_view.pack(fill="both", expand=True)
        self.show_question()

    # ------------------------------------------------------------------
    # أدوات مساعدة (تُستخدم أكثر في المرحلة الثانية)
    # ------------------------------------------------------------------
    def _cancel_pending(self):
        for after_id in self.after_ids:
            try:
                self.after_cancel(after_id)
            except Exception:
                pass
        self.after_ids = []
        # إذا توقفت حركة نجمة في المنتصف نرجعها لحجمها الطبيعي
        try:
            for index in range(len(self.star_items)):
                self._set_star_factor(index, 1.0)
        except tk.TclError:
            pass

    def _back_to_library(self):
        self._cancel_pending()
        self.on_back()

    def destroy(self):
        self._cancel_pending()
        super().destroy()


# ----------------------------------------------------------------------
# اختبار مستقل: python quiz.py [رقم القصة أو id]
# ----------------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("اختبار القصة")
    # لا نجعل النافذة أطول من شاشة اللابتوب (بسبب شريط المهام وتكبير ويندوز)
    win_h = min(600, root.winfo_screenheight() - 120)
    root.geometry(f"1000x{win_h}")

    project_dir = Path(__file__).resolve().parent
    with open(project_dir / "data" / "stories.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    # الملف قد يكون قائمة أو قاموسًا يحتوي مفتاح stories
    stories = data["stories"] if isinstance(data, dict) and "stories" in data else data
    if isinstance(stories, dict):
        stories = list(stories.values())

    chosen = stories[0]
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg.isdigit() and int(arg) < len(stories):
            chosen = stories[int(arg)]
        else:
            chosen = next((s for s in stories if s.get("id") == arg), stories[0])

    def test_back():
        # كما في المهمة: نزيل الشاشة فعلياً ونبقي النافذة مفتوحة
        screen.destroy()
        print("تم الضغط على العودة للمكتبة")

    screen = QuizScreen(root, chosen, project_dir, test_back)
    screen.pack(fill="both", expand=True)
    root.mainloop()
