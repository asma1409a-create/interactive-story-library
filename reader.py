"""reader.py - شاشة قارئ القصص التفاعلي (المرحلة الأساسية)."""

import json
import sys
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path

from PIL import Image, ImageOps, ImageTk

# استخدمي نفس الخط المتفق عليه في الفريق (غيّريه هنا إذا كان لديكم خط آخر)
FONT = "Dubai"

# الألوان
COLOR_BG = "#FFF3D6"
COLOR_TITLE = "#1F4E79"
COLOR_TEXT = "#3B2A1A"
COLOR_PURPLE = "#8E44AD"
COLOR_GOOD = "#1E8449"
COLOR_BLUE = "#2E86C1"
COLOR_DISABLED = "#B8C4CE"
COLOR_PANEL_FALLBACK = "#FFF8E7"
COLOR_BAD_TEXT = "#C0392B"  # لون رسالة تعذر عرض الصورة


class ReaderScreen(tk.Frame):
    def __init__(self, parent, story, project_dir, on_back, on_start_quiz):
        super().__init__(parent, bg=COLOR_BG)
        self.story = story
        self.project_dir = Path(project_dir)
        self.on_back = on_back
        self.on_start_quiz = on_start_quiz

        # قراءة الصفحات من القاموس (بدون كتابتها ثابتة داخل الكود)
        self.pages = story.get("pages", [])

        # متغير حالة الشاشة: فهرس الصفحة الحالية (يبدأ من الصفر)
        self.index_page_current = 0

        # الصور الأصلية (PIL) والمراجع (PhotoImage) - مهم نحتفظ بها حتى لا تختفي
        self.page_original = None
        self.panel_original = None
        self.photo_page_current = None
        self.photo_panel = None

        # مراجع للمرحلة الثانية (حركة تقليب الصفحات)
        self.id_after = None

        self._build_layout()
        self.panel_original = self._open_image(story.get("text_panel", ""))

        # نعيد الرسم كلما أخذت منطقة الصورة أو منطقة النص حجمها الفعلي
        self._last_sizes = {}
        self.image_label.bind("<Configure>", self._on_area_resize)
        self.text_canvas.bind("<Configure>", self._on_area_resize)
        self.page_show()

    # ------------------------------------------------------------------
    # بناء الواجهة
    # ------------------------------------------------------------------
    def _build_layout(self):
        # الشريط العلوي: زر العودة + عنوان القصة
        top_bar = tk.Frame(self, bg=COLOR_BG, height=56)
        top_bar.pack(side="top", fill="x")
        top_bar.pack_propagate(False)

        self.back_button = tk.Button(
            top_bar, text="العودة للمكتبة", font=(FONT, 12, "bold"),
            bg=COLOR_PURPLE, fg="white", relief="flat", padx=14, pady=4,
            cursor="hand2", command=self.go_back,
        )
        self.back_button.pack(side="left", padx=14, pady=10)

        self.title_label = tk.Label(
            top_bar, text=self.story.get("title", ""), font=(FONT, 20, "bold"),
            bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self.title_label.pack(side="right", padx=20)

        # شريط التنقل السفلي: نحزمه قبل المحتوى حتى لا ينقص من الشاشة
        nav_bar = tk.Frame(self, bg=COLOR_BG, height=64)
        nav_bar.pack(side="bottom", fill="x")
        nav_bar.pack_propagate(False)

        # الكتاب بالعربي: السابق يمين، والتالي يسار
        self.prev_button = tk.Button(
            nav_bar, text="السابق ▶", font=(FONT, 13, "bold"),
            bg=COLOR_BLUE, fg="white", relief="flat", width=10, pady=4,
            cursor="hand2", command=self.page_previous,
        )
        self.prev_button.pack(side="right", padx=24, pady=12)

        self.next_button = tk.Button(
            nav_bar, text="◀ التالي", font=(FONT, 13, "bold"),
            bg=COLOR_BLUE, fg="white", relief="flat", width=10, pady=4,
            cursor="hand2", command=self.page_next,
        )
        self.next_button.pack(side="left", padx=24, pady=12)

        self.quiz_button = tk.Button(
            nav_bar, text="ابدأ الاختبار", font=(FONT, 13, "bold"),
            bg=COLOR_GOOD, fg="white", relief="flat", width=12, pady=4,
            cursor="hand2", command=self.start_quiz,
        )
        # يظهر فقط في الصفحة الأخيرة (بنفس مكان زر التالي)

        self.page_label = tk.Label(
            nav_bar, text="", font=(FONT, 13, "bold"), bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self.page_label.pack(side="top", expand=True)

        # منطقة المحتوى (بين الشريطين): صورة الصفحة فوق، ولوحة النص تحت
        body = tk.Frame(self, bg=COLOR_BG)
        body.pack(side="top", fill="both", expand=True)

        self.text_canvas = tk.Canvas(
            body, bg=COLOR_BG, highlightthickness=0
        )
        self.text_canvas.place(
            relx=0.01, rely=0.0,
            relwidth=0.98, relheight=1.0
        )
        self.image_label = self.text_canvas
    # ------------------------------------------------------------------
    # أدوات مساعدة
    # ------------------------------------------------------------------
    def _open_image(self, relative_path):
        """يفتح صورة من مسار نسبي داخل المشروع. يرجع None إذا تعذر فتحها."""
        if not relative_path:
            return None
        try:
            path = self.project_dir / str(relative_path).replace("\\", "/")
            return Image.open(path).convert("RGBA")
        except Exception:
            return None

    def _current_page(self):
        if not self.pages:
            return {}
        return self.pages[self.index_page_current]

    # ------------------------------------------------------------------
    # عرض الصفحة
    # ------------------------------------------------------------------
    def page_show(self):
        """عرض صورة الصفحة الحالية ونصها ورقمها معاً."""
        page_data = self._current_page()
        self.page_original = self._open_image(page_data.get("image", ""))
        self._draw_page_image()
        self._draw_page_text()
        self.navigation_update()

    
    def _draw_page_image(self):
        canvas = self.text_canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()

        if width < 20 or height < 20:
            return

        canvas.delete("all")

        if self.page_original is None:
            canvas.create_text(
                width // 2, height // 2,
                text="تعذر عرض صورة هذه الصفحة",
                fill=COLOR_BAD_TEXT,
                font=(FONT, 16)
            )
            return

        fitted = ImageOps.fit(
            self.page_original,
            (width, height),
            Image.LANCZOS
        ).convert("RGBA")

        if self.panel_original is not None:
            panel = ImageOps.contain(
                self.panel_original,
                (int(width * 0.32), int(height * 0.26)),
                Image.LANCZOS
            )

            panel_w, panel_h = panel.size

            x = width - panel_w - 20
            y = height - panel_h - 20

            fitted.alpha_composite(panel, (x, y))

        else:
            panel_w = int(width * 0.40)
            panel_h = int(height * 0.25)
            x = width - panel_w - 20
            y = height - panel_h - 20

        self.photo_page_current = ImageTk.PhotoImage(fitted)

        canvas.create_image(
            0, 0,
            image=self.photo_page_current,
            anchor="nw"
        )

        if self.panel_original is None:
            canvas.create_rectangle(
                x, y, x + panel_w, y + panel_h,
                fill=COLOR_PANEL_FALLBACK,
                outline=""
            )

        size = 24
        item = canvas.create_text(
            x + panel_w // 2,
            y + panel_h // 2,
            text="\u200F" + self._current_page().get("text", "") + "\u200F",
            width=int(panel_w * 0.64),
            font=(FONT, size, "bold"),
            fill=COLOR_TEXT,
            justify="center"
        )

        while size > 10:
            box = canvas.bbox(item)
            if box is None or (box[3] - box[1]) <= panel_h * 0.60:
                break
            size -= 1
            canvas.itemconfig(
                item, font=(FONT, size, "bold")
            )

    def _draw_page_text(self):
        pass


    def _on_area_resize(self, event):
        # نعيد الرسم فقط إذا تغيّر الحجم فعلاً (حتى لا نكرر الرسم بلا داعي)
        size = (event.width, event.height)
        if self._last_sizes.get(event.widget) != size:
            self._last_sizes[event.widget] = size
            self.after_idle(self._redraw)

    def _redraw(self):
        if not self.winfo_exists():
            return
        self._draw_page_image()
        self._draw_page_text()

    # ------------------------------------------------------------------
    # التنقل
    # ------------------------------------------------------------------
    
    def page_next(self):
        if self.index_page_current < len(self.pages) - 1:
            self.animate_page(1)

    def page_previous(self):
        if self.index_page_current > 0:
            self.animate_page(-1)

   
    def animate_page(self, direction):
        if self.id_after is not None:
            return

        canvas = self.text_canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()

        old_image = ImageTk.getimage(
            self.photo_page_current
        ).convert("RGBA")

        self.index_page_current += direction
        self.page_show()

        tiles = []
        tile_size = 80

        for y in range(0, height, tile_size):
            for x in range(0, width, tile_size):
                tile = old_image.crop((
                    x, y,
                    min(x + tile_size, width),
                    min(y + tile_size, height)
                ))

                photo = ImageTk.PhotoImage(tile)
                item = canvas.create_image(
                    x + tile.width / 2,
                    y + tile.height / 2,
                    image=photo
                )

                tiles.append({
                    "image": tile,
                    "photo": photo,
                    "item": item,
                    "x": x + tile.width / 2,
                    "y": y + tile.height / 2
                })

        frames = 15

        def step(n=0):
            progress = n / frames

            for tile in tiles:
                delay = (
                    1 - tile["x"] / width
                    if direction == 1
                    else tile["x"] / width
                ) * 0.25

                p = max(0, min(
                    1, (progress - delay) / 0.75
                ))

                scale = 1 - p

                if scale <= 0.05:
                    canvas.delete(tile["item"])
                    continue

                image = tile["image"].resize((
                    max(1, int(tile["image"].width * scale)),
                    max(1, int(tile["image"].height * scale))
                ), Image.LANCZOS)

                tile["photo"] = ImageTk.PhotoImage(image)

                canvas.itemconfig(
                    tile["item"], image=tile["photo"]
                )

                canvas.coords(
                    tile["item"],
                    tile["x"] + direction * p * 60,
                    tile["y"]
                )

            if n < frames:
                self.id_after = self.after(
                    40, lambda: step(n + 1)
                )
            else:
                self.id_after = None
                self.page_show()

        step()

      


    def navigation_update(self):
        """تحديث رقم الصفحة، وتفعيل/تعطيل الأزرار، وإظهار زر الاختبار."""
        total = len(self.pages)
        current_number = self._current_page().get("page", self.index_page_current + 1)
        self.page_label.config(text=f"الصفحة {current_number} من {total}")

        # زر السابق: معطّل في الصفحة الأولى
        if self.index_page_current == 0:
            self.prev_button.config(state="disabled", bg=COLOR_DISABLED, cursor="arrow")
        else:
            self.prev_button.config(state="normal", bg=COLOR_BLUE, cursor="hand2")

        # الصفحة الأخيرة: نخفي التالي ونظهر زر الاختبار
        is_last = total == 0 or self.index_page_current >= total - 1
        self.next_button.pack_forget()
        self.quiz_button.pack_forget()
        shown = self.quiz_button if is_last else self.next_button
        # before=page_label يحفظ ترتيب العناصر داخل الشريط
        shown.pack(side="left", padx=24, pady=12, before=self.page_label)

    # ------------------------------------------------------------------
    # الربط مع بقية التطبيق
    # ------------------------------------------------------------------
    def go_back(self):
        self.on_back()

    def start_quiz(self):
        self.on_start_quiz(self.story)

    def destroy(self):
        # للمرحلة الثانية: نلغي أي حركة معلّقة قبل التدمير
        if self.id_after is not None:
            try:
                self.after_cancel(self.id_after)
            except Exception:
                pass
            self.id_after = None
        super().destroy()


# ----------------------------------------------------------------------
# اختبار الشاشة بشكل مستقل: python reader.py [رقم أو id القصة]
# ----------------------------------------------------------------------
if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent

    with open(project_dir / "data" / "stories.json", encoding="utf-8") as f:
        data = json.load(f)
    stories = data if isinstance(data, list) else data.get("stories", [])

    # اختيار القصة من الطرفية (مثل: python reader.py noor)، وإلا الأولى
    chosen = stories[0]
    if len(sys.argv) > 1:
        key = sys.argv[1]
        for index, item in enumerate(stories):
            if item.get("id") == key or str(index) == key:
                chosen = item
                break

    root = tk.Tk()
    root.title("اختبار شاشة القارئ")
    screen_h = root.winfo_screenheight()
    win_h = min(600, screen_h - 180)
    root.geometry(f"1000x{win_h}+60+20")
    root.minsize(800, 480)

    def test_back():
        print("تم الضغط على العودة للمكتبة")

    def test_start_quiz(story):
        print("بدء الاختبار للقصة:", story.get("id"))

    screen = ReaderScreen(root, chosen, project_dir, test_back, test_start_quiz)
    screen.pack(fill="both", expand=True)
    root.mainloop()
