import tkinter as tk
from PIL import Image, ImageTk
import json 
from pathlib import Path 

def load_stories(project_dir):
    file_path = Path(project_dir) / "data" / "stories.json"

    with open(file_path, "r", encoding="utf-8") as file:
         stories = json.load(file)

    return stories 

class LibraryScreen(tk.Frame):

    def __init__(self, parent, stories, project_dir, on_select):
     super(). __init__(parent)

     self.stories = stories
     self.project_dir = Path (project_dir)
     self.on_select = on_select
     self.images= []

     self.configure(bg="#FFF5E6")

     self.title_label =tk.Label(self,
                                 text="مكتبة القصص المصورة للأطفال",
                                 font=("Dubai", 26, "bold"),
                                 bg="#FFF5E6",
                                 fg="#5D4037")
     self.title_label.pack(pady=25)

     self.cards_frame = tk.Frame(self,
                                 bg="#FFF5E6")
     self.cards_frame.pack(pady=20)

     for story in self.stories:
         card = tk.Frame(self.cards_frame,
                         bg="#FFF5E6",
                         padx=15,
                         pady=15)
         card.pack(side="right", padx=15)

         cover_path =self.project_dir / story["cover"]

         image =Image.open(cover_path)
         image = image.resize((230, 260), Image.LANCZOS)

         photo =ImageTk.PhotoImage(image)
         self.images.append(photo)

         cover_label =tk.Label(card,
                               image=photo,
                               bg="#FFF5E6")
         cover_label.pack()

         title = tk.Label(card,
                          text=story["title"],
                          font=("Arial", 14, "bold"),
                          bg="#FFF5E6",
                          fg="#5D4037",
                          wraplength=200)
         title.pack(pady=10)

         theme =tk.Label(card,
                         text= story["theme"],
                         font=("Arial",12),
                         bg="#FFF5E6",
                         fg="#777777")
         theme.pack(pady=5)

         read_button =tk.Button(card,
                                text="اقرأ القصة",
                                font=("Arial", 14 ,"bold"),
                                     bg="#E8A94D",
                                      fg = "#FFF5E6",
                                      command=lambda s=story: self .on_select(s))
         read_button.pack(pady=10)

if __name__ == "__main__":
    root =tk.Tk()
    root.title("مكتبة القصص المصورة")
    root.geometry("1000x600")

    project_dir = Path(__file__).parent
    stories = load_stories(project_dir)

    screen = LibraryScreen(root,
                           stories,
                           project_dir,
                           lambda story: print(story["title"]))
    screen.pack(fill="both", expand=True)

    root.mainloop()

                                      
                                      






     

     