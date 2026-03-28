import customtkinter as ctk
from tkinter import messagebox
from PyPDF2 import PdfReader, PdfWriter, PdfMerger
import subprocess
import os
import time
import tempfile

try:
    from PIL import Image
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False

COLORS = {
    "bg": "#1E1E1E",
    "accent": "#007AFF", 
    "success": "#28C840", 
    "danger": "#FF3B30",
    "secondary_bg": "#2D2D2D",
    "warning": "#E67E22",
    "border": "#3A3A3A"
}

ctk.set_appearance_mode("dark")

class PrintFlowApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("PrintFlow")
        self.geometry("900x750")
        self.configure(fg_color=COLORS["bg"])
        
        self.pdf_path = None
        self.current_pdf_idx = 0
        self.total_pages = 0
        self.preview_images = {}

        self.grid_columnconfigure(0, weight=1) 
        self.grid_columnconfigure(1, weight=1) 
        self.grid_rowconfigure(0, weight=1)

        # ====== SOL PANEL ======
        self.left_panel = ctk.CTkFrame(self, fg_color="transparent")
        self.left_panel.grid(row=0, column=0, sticky="nsew", padx=30, pady=30)

        self.label = ctk.CTkLabel(self.left_panel, text="PrintFlow", font=("SF Pro Display", 36, "bold"), text_color=COLORS["accent"])
        self.label.pack(pady=(10, 5))

        self.sub_label = ctk.CTkLabel(self.left_panel, text="Seçici Baskı Asistanı", font=("SF Pro Text", 14), text_color="gray")
        self.sub_label.pack(pady=(0, 20))

        self.btn_select = ctk.CTkButton(self.left_panel, text="📄 PDF SEÇ (Tek veya Çoklu)", 
                                       fg_color=COLORS["accent"], hover_color="#005BBF", 
                                       font=("SF Pro Text", 15, "bold"),
                                       corner_radius=12, height=45, command=self.load_pdf_native)
        self.btn_select.pack(pady=(10, 5), fill="x")

        self.btn_select_img = ctk.CTkButton(self.left_panel, text="🖼 FOTOĞRAF SEÇ (Çoklu)", 
                                       fg_color="#8E8E93", hover_color="#636366", 
                                       font=("SF Pro Text", 15, "bold"),
                                       corner_radius=12, height=45, command=self.load_images_native)
        self.btn_select_img.pack(pady=(0, 10), fill="x")

        self.path_entry = ctk.CTkEntry(self.left_panel, placeholder_text="Dosya yolunu yapıştır ve Enter'a bas...", 
                                      height=35, corner_radius=8, border_width=1, border_color=COLORS["border"])
        self.path_entry.pack(pady=(5, 5), fill="x")
        self.path_entry.bind("<Return>", lambda e: self.load_from_entry())

        self.file_info = ctk.CTkLabel(self.left_panel, text="Lütfen bir dosya seçin", font=("SF Pro Text", 12), text_color="#AAAAAA")
        self.file_info.pack(pady=5)

        self.status_card = ctk.CTkFrame(self.left_panel, fg_color=COLORS["secondary_bg"], corner_radius=15)
        self.status_card.pack(pady=20, fill="x")
        
        self.status_label = ctk.CTkLabel(self.status_card, text="Bekleniyor...", font=("SF Pro Display", 22, "bold"))
        self.status_label.pack(pady=20)

        self.btn_print = ctk.CTkButton(self.left_panel, text="Bu Sayfayı Yazdır", fg_color=COLORS["success"], 
                                        state="disabled", corner_radius=12, height=60, 
                                        font=("SF Pro Text", 20, "bold"), command=self.print_current_page)
        self.btn_print.pack(pady=10, fill="x")

        self.progress_bar = ctk.CTkProgressBar(self.left_panel, progress_color=COLORS["accent"])
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=20, fill="x")

        # ====== SAĞ PANEL ======
        self.right_panel = ctk.CTkFrame(self, fg_color=COLORS["secondary_bg"], corner_radius=20, border_width=1, border_color=COLORS["border"])
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=30, pady=30)

        self.preview_label = ctk.CTkLabel(self.right_panel, text="Önizleme burada görünecek", text_color="gray")
        self.preview_label.pack(expand=True, fill="both", padx=20, pady=20)

        self.btn_skip = ctk.CTkButton(self.right_panel, text="⏭ Bu Sayfayı Atla", fg_color=COLORS["danger"], 
                                      hover_color="#CC2F26", state="disabled", corner_radius=10, height=40,
                                      font=("SF Pro Text", 13, "bold"), command=self.skip_page)
        self.btn_skip.pack(pady=(0, 20), padx=40, fill="x")

        self.page_num_label = ctk.CTkLabel(self.right_panel, text="", font=("SF Pro Text", 12))
        self.page_num_label.pack(pady=(0, 20))

    def load_pdf_native(self):
        """Birden fazla PDF seçilirse onları birleştirir."""
        try:
            result = subprocess.run(
                ["zenity", "--file-selection", "--multiple", "--separator=|", 
                 "--title=PDF Dosyalarını Seç", "--file-filter=*.pdf"], 
                capture_output=True, text=True
            )
            raw_output = result.stdout.strip()
            if raw_output:
                paths = raw_output.split("|")
                if len(paths) > 1:
                    self.status_label.configure(text="PDF'ler Birleştiriliyor...")
                    self.update()
                    merger = PdfMerger()
                    for p in paths:
                        merger.append(p)
                    
                    temp_pdf = os.path.join(tempfile.gettempdir(), "merged_printflow.pdf")
                    merger.write(temp_pdf)
                    merger.close()
                    self.setup_document(temp_pdf, f"{len(paths)} PDF Birleştirildi")
                else:
                    self.setup_document(paths[0], os.path.basename(paths[0]))
        except Exception as e:
            messagebox.showerror("Hata", f"PDF yüklenirken hata oluştu: {e}")

    def load_images_native(self):
        if not PILLOW_AVAILABLE: return
        try:
            result = subprocess.run(
                ["zenity", "--file-selection", "--multiple", "--separator=|", 
                 "--title=Fotoğrafları Seç", "--file-filter=*.png *.jpg *.jpeg *.bmp"], 
                capture_output=True, text=True
            )
            raw_output = result.stdout.strip()
            if raw_output:
                paths = raw_output.split("|")
                images = [Image.open(p).convert("RGB") for p in paths if os.path.exists(p)]
                if images:
                    temp_pdf_path = os.path.join(tempfile.gettempdir(), "printflow_images.pdf")
                    images[0].save(temp_pdf_path, save_all=True, append_images=images[1:])
                    self.setup_document(temp_pdf_path, f"{len(paths)} Adet Fotoğraf")
        except Exception as e:
            messagebox.showerror("Hata", f"Resimler işlenirken hata oluştu: {e}")

    def load_from_entry(self):
        path = self.path_entry.get().strip().replace("'", "").replace('"', '')
        if os.path.exists(path):
            self.setup_document(path, os.path.basename(path))

    def setup_document(self, path, display_name):
        self.pdf_path = path
        try:
            reader = PdfReader(path)
            self.total_pages = len(reader.pages)
            self.current_pdf_idx = 0
            self.preview_images = {}
            self.file_info.configure(text=f"Dosya: {display_name} ({self.total_pages} Sayfa)")
            self.btn_print.configure(state="normal", text="1. Sayfayı Yazdır", fg_color=COLORS["success"])
            self.btn_skip.configure(state="normal")
            self.status_label.configure(text="Yazdırmaya Hazır")
            self.update_preview()
        except Exception as e:
            messagebox.showerror("Hata", f"Döküman hazırlanamadı: {e}")

    def get_preview(self, idx):
        if idx in self.preview_images: return self.preview_images[idx]
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                cmd = ["pdftoppm", "-f", str(idx+1), "-l", str(idx+1), "-singlefile", "-jpeg", "-scale-to-x", "450", self.pdf_path, os.path.join(temp_dir, "pre")]
                subprocess.run(cmd, check=True, capture_output=True)
                img_path = os.path.join(temp_dir, "pre.jpg")
                if os.path.exists(img_path):
                    pil_img = Image.open(img_path)
                    ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(380, 480))
                    self.preview_images[idx] = ctk_img
                    return ctk_img
        except: return None

    def update_preview(self):
        if self.current_pdf_idx < self.total_pages:
            self.preview_label.configure(text="Yükleniyor...", image=None)
            self.update()
            img = self.get_preview(self.current_pdf_idx)
            if img:
                self.preview_label.configure(image=img, text="")
                self.page_num_label.configure(text=f"Şu anki Sayfa: {self.current_pdf_idx + 1} / {self.total_pages}")
        else:
            self.preview_label.configure(image=None, text="Bitti!")
            self.btn_print.configure(state="disabled", text="Baskı Tamamlandı")
            self.btn_skip.configure(state="disabled")

    def print_current_page(self):
        reader = PdfReader(self.pdf_path)
        writer = PdfWriter()
        writer.add_page(reader.pages[self.current_pdf_idx])
        temp = f"/tmp/pflow_{self.current_pdf_idx}.pdf"
        with open(temp, "wb") as f:
            writer.write(f)
        subprocess.run(["lpr", "-o", "fit-to-page", temp])
        time.sleep(0.5)
        if os.path.exists(temp): os.remove(temp)
        prev_idx = self.current_pdf_idx + 1
        self.current_pdf_idx += 1
        self.progress_bar.set(self.current_pdf_idx / self.total_pages)
        if self.current_pdf_idx < self.total_pages:
            self.status_label.configure(text=f"Sayfa {prev_idx} Çıktı!\nKağıdı Çevir ve Koy.")
            self.btn_print.configure(text=f"{self.current_pdf_idx + 1}. Sayfayı Yazdır", fg_color=COLORS["warning"])
            self.update_preview()
        else:
            self.update_preview()
            self.status_label.configure(text="Tüm Sayfalar Basıldı!")

    def skip_page(self):
        if self.current_pdf_idx < self.total_pages:
            self.current_pdf_idx += 1
            self.progress_bar.set(self.current_pdf_idx / self.total_pages)
            if self.current_pdf_idx < self.total_pages:
                self.btn_print.configure(text=f"{self.current_pdf_idx + 1}. Sayfayı Yazdır")
            self.update_preview()

if __name__ == "__main__":
    app = PrintFlowApp()
    app.mainloop()