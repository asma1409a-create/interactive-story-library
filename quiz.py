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
COLOR_CARD = "white"
COLOR_TITLE = "#1F4E79"
COLOR_OPTION = "#EAF2FB"
COLOR_OPTION_HOVER = "#D2E5F7"
COLOR_GOOD = "#1E8449"
COLOR_BAD = "#C0392B"
COLOR_STAR = "#E6A100"
COLOR_PURPLE = "#8E44AD"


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

        # عناصر الواجهة التي نحتاج الرجوع لها
        self.option_buttons = []
        self.result_frame = None
        self.after_ids = []          # للمرحلة الثانية (إلغاء الحركات)
        self.bg_original = None
        self.bg_photo = None         # مهم: نحتفظ بالمرجع حتى لا تختفي الصورة
        self._last_bg_size = (0, 0)

        self.pack_propagate(False)
        self._build_background()
        self._build_layout()
        self.bind("<Configure>", self._on_resize)

        if self.total == 0:
            self.question_label.config(text="لا توجد أسئلة لهذه القصة")
            self.next_button.config(state="disabled")
        else:
            self.restart_quiz(first_time=True)

    # ------------------------------------------------------------------
    # بناء الواجهة
    # ------------------------------------------------------------------
    def _build_background(self):
        self.bg_label = tk.Label(self, bg=COLOR_BG, font=(FONT, 16))
        self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        path = self.story.get("quiz_background", "")
        try:
            self.bg_original = Image.open(self.project_dir / path).convert("RGB")
        except Exception:
            self.bg_original = None
            self.bg_label.config(text="تعذر تحميل خلفية الاختبار", fg=COLOR_BAD)

    def _build_layout(self):
        # زر العودة للمكتبة (أعلى اليسار)
        self.back_button = tk.Button(
            self, text="المكتبة", font=(FONT, 12, "bold"),
            bg=COLOR_PURPLE, fg="white", bd=0, padx=14, pady=4,
            command=self.on_back,
        )
        self.back_button.place(x=15, y=15)

        # بطاقة الاختبار: تأخذ نسبة من حجم النافذة فلا تتقص
        self.card = tk.Frame(self, bg=COLOR_CARD, bd=5, relief="ridge")
        self.card.place(relx=0.5, rely=0.54, anchor="center",
                        relwidth=0.86, relheight=0.86)

        # الشريط السفلي يُحجز أولاً حتى لا يُقص زر التالي أبداً
        self.bottom_bar = tk.Frame(self.card, bg=COLOR_CARD)
        self.bottom_bar.pack(side="bottom", fill="x")

        # الصف العلوي: عداد الأسئلة + النجوم
        top = tk.Frame(self.card, bg=COLOR_CARD)
        top.pack(fill="x", pady=(6, 0), padx=20)
        self.counter_label = tk.Label(top, font=(FONT, 15, "bold"),
                                      bg=COLOR_CARD, fg=COLOR_TITLE)
        self.counter_label.pack(side="right")
        # النجوم تُرسم على Canvas حتى نقدر نحركها
        self.star_size = 20
        self.stars_canvas = tk.Canvas(
            top, width=self.total * 46 + 4, height=46,
            bg=COLOR_CARD, highlightthickness=0)
        self.stars_canvas.pack(side="left")
        self.star_items = []
        for i in range(self.total):
            item = self.stars_canvas.create_polygon(
                self._star_points(i, 1.0), outline=COLOR_STAR, width=2,
                fill="", joinstyle="round")
            self.star_items.append(item)

        # نص السؤال
        self.question_label = tk.Label(
            self.card, font=(FONT, 18, "bold"), bg=COLOR_CARD,
            fg=COLOR_TITLE, wraplength=600, justify="center",
        )
        self.question_label.pack(fill="x", padx=20, pady=(6, 4))

        # الخيارات
        self.options_frame = tk.Frame(self.card, bg=COLOR_CARD)
        self.options_frame.pack(fill="x", padx=60)

        # رسالة التشجيع / المحاولة
        self.message_label = tk.Label(self.card, font=(FONT, 14, "bold"),
                                      bg=COLOR_CARD, wraplength=600)
        self.message_label.pack(pady=2)

        # زر السؤال التالي
        self.next_button = tk.Button(
            self.bottom_bar, text="السؤال التالي", font=(FONT, 14, "bold"),
            bg=COLOR_GOOD, fg="white", disabledforeground="#EEEEEE",
            bd=0, padx=24, pady=4, command=self.next_question,
        )
        self.next_button.pack(pady=(0, 8))

    def _on_resize(self, event):
        if event.widget is not self:
            return
        w, h = event.width, event.height
        # تحديث التفاف النصوص حسب عرض الشاشة
        wrap = max(200, int(w * 0.82) - 120)
        self.question_label.config(wraplength=wrap)
        self.message_label.config(wraplength=wrap)
        for btn in self.option_buttons:
            btn.config(wraplength=wrap - 40)

        # تحديث الخلفية مع الحفاظ على النسبة
        if self.bg_original is None or w < 50 or h < 50:
            return
        if (w, h) == self._last_bg_size:
            return
        self._last_bg_size = (w, h)
        img = ImageOps.contain(self.bg_original, (w, h))
        self.bg_photo = ImageTk.PhotoImage(img)
        self.bg_label.config(image=self.bg_photo)

    # ------------------------------------------------------------------
    # عرض السؤال والخيارات
    # ------------------------------------------------------------------
    def show_question(self):
        question = self.questions[self.current_question_index]
        self.question_answered = False
        self.star_awarded = False

        self.counter_label.config(
            text=f"السؤال {self.current_question_index + 1} من {self.total}")
        self.question_label.config(text=question["question"])
        self.message_label.config(text="")

        # حذف أزرار السؤال السابق
        for btn in self.option_buttons:
            btn.destroy()
        self.option_buttons = []

        # حلقة for لإنشاء الخيارات
        for option in question["options"]:
            btn = tk.Button(
                self.options_frame, text=option, font=(FONT, 15, "bold"),
                bg=COLOR_OPTION, fg=COLOR_TITLE, activebackground=COLOR_OPTION_HOVER,
                disabledforeground="#777777", bd=0, wraplength=560,
                # option=option يحل مشكلة التقاط آخر متغير في lambda
                command=lambda option=option: self.check_answer(option),
            )
            btn.pack(fill="x", pady=3, ipady=3)
            self.option_buttons.append(btn)

        # زر التالي: معطل في بداية كل سؤال، ويختفي في السؤال الأخير
        self.next_button.config(state="disabled", bg="#AAB7B8")
        if self.current_question_index == self.total - 1:
            self.next_button.pack_forget()
        else:
            self.next_button.pack(pady=(0, 8))

        self.update_stars()

    # ------------------------------------------------------------------
    # التحقق من الإجابة
    # ------------------------------------------------------------------
    def check_answer(self, selected):
        if self.question_answered:      # يمنع احتساب النجمة مرتين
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
        for btn in self.option_buttons:
            btn.config(state="disabled")
            if btn.cget("text") == selected:
                btn.config(bg="#D5F5E3", fg=COLOR_GOOD)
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
        cx = 24 + index * 46
        cy = 24
        outer = self.star_size * factor
        inner = outer * 0.45
        points = []
        for k in range(10):
            radius = outer if k % 2 == 0 else inner
            angle = -math.pi / 2 + k * math.pi / 5
            points += [cx + radius * math.cos(angle), cy + radius * math.sin(angle)]
        return points

    def update_stars(self):
        """تحديث الألوان فقط حسب النتيجة (بدون أي حركة)."""
        filled = min(self.score, self.total)
        for i, item in enumerate(self.star_items):
            self.stars_canvas.itemconfig(item, fill=COLOR_STAR if i < filled else "")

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
            self.stars_canvas.coords(self.star_items[index],
                                     *self._star_points(index, factors[n]))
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
        if not self.question_answered:
            return
        self._cancel_pending()
        self.current_question_index += 1
        self.show_question()

    # ------------------------------------------------------------------
    # النتيجة والاحتفال الثابت
    # ------------------------------------------------------------------
    def show_result(self):
        self.card.place_forget()
        self.back_button.place_forget()

        # حجم نسبي (وليس ثابت) حتى لا يُقص المحتوى
        self.result_frame = tk.Frame(self, bg=COLOR_CARD, bd=6, relief="ridge")
        self.result_frame.place(relx=0.5, rely=0.5, anchor="center",
                                relwidth=0.8, relheight=0.88)

        # طبقة الاحتفال المتحرك خلف المحتوى
        self.confetti_canvas = tk.Canvas(self.result_frame, bg=COLOR_CARD,
                                         highlightthickness=0)
        self.confetti_canvas.place(x=0, y=0, relwidth=1, relheight=1)

        # صندوق داخلي يتمركز ويأخذ حجم محتواه فقط
        box = tk.Frame(self.result_frame, bg=COLOR_CARD)
        box.place(relx=0.5, rely=0.5, anchor="center")

        lines = [
            ("🎉 مبروك يا بطل! 🎉", 28, "#8E44AD"),
            ("★ " * self.score, 44, "#E6A100"),
            (f"حصلت على {self.score} من {self.total} نجوم!", 22, "#1F4E79"),
            ("أجبت عن كل الأسئلة بنجاح", 16, "#1E8449"),
        ]
        for text, size, color in lines:
            tk.Label(box, text=text, font=(FONT, size, "bold"),
                     fg=color, bg=COLOR_CARD).pack(pady=6)

        buttons = tk.Frame(box, bg=COLOR_CARD)
        buttons.pack(pady=(14, 0))
        tk.Button(buttons, text="إعادة الاختبار", font=(FONT, 15, "bold"),
                  bg=COLOR_GOOD, fg="white", bd=0, padx=20, pady=6,
                  command=self.restart_quiz).pack(side="left", padx=10)
        tk.Button(buttons, text="العودة للمكتبة", font=(FONT, 15, "bold"),
                  bg=COLOR_PURPLE, fg="white", bd=0, padx=20, pady=6,
                  command=self.on_back).pack(side="left", padx=10)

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
        for i, item in enumerate(self.star_items):   # إرجاع حجم النجوم الطبيعي
            self.stars_canvas.coords(item, *self._star_points(i, 1.0))

        self.back_button.place(x=15, y=15)
        self.card.place(relx=0.5, rely=0.54, anchor="center",
                        relwidth=0.86, relheight=0.86)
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
            for i, item in enumerate(self.star_items):
                self.stars_canvas.coords(item, *self._star_points(i, 1.0))
        except tk.TclError:
            pass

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
