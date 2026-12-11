"""Run the interactive story library and coordinate its screens."""

import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import reader
from library import LibraryScreen, load_stories
from quiz import QuizScreen


class StoryLibraryApp:
    def __init__(self, root):
        self.root = root
        self.project_dir = Path(__file__).resolve().parent
        self.stories = load_stories(self.project_dir)
        self.screen = None

        self.root.title("مكتبة القصص المصورة للأطفال")
        self.root.geometry("1000x600")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.show_library()

    def _remove_screen(self):
        if self.screen is not None:
            screen = self.screen
            self.screen = None
            screen.destroy()

    def _show_screen(self, screen_class, *args, **kwargs):
        # Destroying the old screen lets it cancel its own scheduled callbacks.
        self._remove_screen()
        self.screen = screen_class(self.root, *args, **kwargs)
        self.screen.pack(fill="both", expand=True)

    def show_library(self):
        self._show_screen(
            LibraryScreen, self.stories, self.project_dir, self.show_reader,
        )

    def show_reader(self, story):
        reader_screen = getattr(reader, "ReaderScreen", None)
        if reader_screen is None:
            messagebox.showinfo(
                "القراءة غير متاحة حاليًا",
                "ستتوفر قراءة هذه القصة عند إضافة شاشة القراءة.",
                parent=self.root,
            )
            return

        # ReaderScreen calls on_finish() when the child proceeds to the quiz.
        # It calls on_back() to return to the library and cleans up in destroy().
        self._show_screen(
            reader_screen, story, self.project_dir,
            on_back=self.show_library,
            on_finish=lambda: self.show_quiz(story),
        )

    def show_quiz(self, story):
        self._show_screen(QuizScreen, story, self.project_dir, self.show_library)

    def close(self):
        self._remove_screen()
        self.root.destroy()


def main():
    root = tk.Tk()
    StoryLibraryApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
