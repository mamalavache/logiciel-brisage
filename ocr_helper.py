#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
OCR Helper - Outil d'aide pour calibrer l'OCR
Permet de définir visuellement les zones de capture et tester différentes technologies OCR
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pyautogui
from PIL import Image, ImageTk, ImageDraw, ImageEnhance, ImageOps, ImageFilter
import pytesseract
import cv2
import numpy as np
import re
import os
from datetime import datetime

class OCRHelperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🔍 OCR Helper - Calibrateur de zones de capture")
        self.root.geometry("1200x800")
        
        # Variables
        self.screenshot = None
        self.photo = None
        self.canvas = None
        self.zones = []  # Liste des zones définies
        self.current_zone = None
        self.drawing = False
        self.start_x = 0
        self.start_y = 0
        
        self.setup_ui()
        self.setup_hotkeys()
        
    def setup_ui(self):
        # Frame principal
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Titre
        title = ttk.Label(main_frame, text="🔍 OCR Helper", font=("Arial", 16, "bold"))
        title.pack(pady=(0, 10))
        
        # Barre d'outils
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(toolbar, text="🎯 Zone autour souris (F9)", command=self.capture_around_mouse).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="📁 Charger image", command=self.load_image).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="🗑️ Effacer zones", command=self.clear_zones).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="💾 Sauvegarder config", command=self.save_config).pack(side=tk.LEFT, padx=5)
        
        # Frame principal divisé
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # Zone image (gauche)
        image_frame = ttk.LabelFrame(content_frame, text="📷 Zone de capture", padding=10)
        image_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # Canvas pour l'image avec scrollbars
        canvas_frame = ttk.Frame(image_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL)
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL)
        
        self.canvas = tk.Canvas(canvas_frame, bg="lightgray", 
                               yscrollcommand=v_scrollbar.set, 
                               xscrollcommand=h_scrollbar.set)
        
        v_scrollbar.config(command=self.canvas.yview)
        h_scrollbar.config(command=self.canvas.xview)
        
        # Pack scrollbars et canvas
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Bind des événements de dessin
        self.canvas.bind("<ButtonPress-1>", self.start_draw)
        self.canvas.bind("<B1-Motion>", self.draw_rectangle)
        self.canvas.bind("<ButtonRelease-1>", self.end_draw)
        
        # Instructions
        instructions = ttk.Label(image_frame, text="Instructions: F9 pour capturer autour de la souris • Double-clic zone pour tester OCR", 
                                font=("Arial", 9), foreground="blue")
        instructions.pack(pady=5)
        
        # Panel de droite
        right_panel = ttk.Frame(content_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Liste des zones
        zones_frame = ttk.LabelFrame(right_panel, text="📝 Zones définies", padding=10)
        zones_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.zones_listbox = tk.Listbox(zones_frame, height=6, font=("Consolas", 9))
        self.zones_listbox.pack(fill=tk.X)
        self.zones_listbox.bind("<Double-1>", self.test_zone_ocr)
        
        # Boutons de gestion des zones
        zones_buttons = ttk.Frame(zones_frame)
        zones_buttons.pack(fill=tk.X, pady=(5, 0))
        ttk.Button(zones_buttons, text="🔍 Tester OCR", command=self.test_zone_ocr).pack(side=tk.LEFT, padx=2)
        ttk.Button(zones_buttons, text="❌ Supprimer", command=self.delete_zone).pack(side=tk.LEFT, padx=2)
        
        # Options OCR
        ocr_frame = ttk.LabelFrame(right_panel, text="⚙️ Options OCR", padding=10)
        ocr_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Technologies OCR avec paramètres optimaux par défaut
        self.ocr_tech = tk.StringVar(value="opencv")  # OpenCV + Tesseract optimal
        ttk.Radiobutton(ocr_frame, text="Tesseract", variable=self.ocr_tech, value="tesseract").pack(anchor=tk.W)
        ttk.Radiobutton(ocr_frame, text="OpenCV + Tesseract ⭐", variable=self.ocr_tech, value="opencv").pack(anchor=tk.W)
        ttk.Radiobutton(ocr_frame, text="EasyOCR", variable=self.ocr_tech, value="easyocr").pack(anchor=tk.W)
        
        # Preprocessing avec contraste élevé par défaut
        self.preprocessing = tk.StringVar(value="high_contrast")  # Contraste élevé optimal
        ttk.Label(ocr_frame, text="Preprocessing:").pack(anchor=tk.W, pady=(10, 0))
        ttk.Radiobutton(ocr_frame, text="Standard", variable=self.preprocessing, value="standard").pack(anchor=tk.W)
        ttk.Radiobutton(ocr_frame, text="Contraste élevé", variable=self.preprocessing, value="high_contrast").pack(anchor=tk.W)
        ttk.Radiobutton(ocr_frame, text="Débruitage", variable=self.preprocessing, value="denoise").pack(anchor=tk.W)
        ttk.Radiobutton(ocr_frame, text="Binarisation", variable=self.preprocessing, value="binary").pack(anchor=tk.W)
        
        # Zone de résultats détaillés
        results_frame = ttk.LabelFrame(right_panel, text="🔍 Résultats OCR - Tests en temps réel", padding=10)
        results_frame.pack(fill=tk.BOTH, expand=True)
        
        self.results_text = tk.Text(results_frame, height=20, wrap=tk.WORD, font=("Consolas", 9))
        self.results_text.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbar pour résultats
        results_scroll = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_text.yview)
        self.results_text.config(yscrollcommand=results_scroll.set)
        
        # Message d'accueil avec instructions
        self.log_result("🎯 OCR Helper - Tests de détection intelligente")
        self.log_result("📍 Position ta souris sur un tooltip et appuie sur F9")
        self.log_result("⏰ Logs en temps réel activés")
        self.log_result("=" * 70)
    
    def setup_hotkeys(self):
        """Configure les raccourcis clavier."""
        try:
            import keyboard
            import threading
            
            def hotkey_listener():
                try:
                    keyboard.add_hotkey('f9', lambda: self.root.after(0, self.capture_around_mouse), suppress=True)
                    self.log_result("⌨️ Raccourci F9 configuré pour capture autour souris")
                    keyboard.wait('f12')  # Attendre F12 pour quitter
                except Exception as e:
                    self.log_result(f"⚠️ Erreur hotkeys: {e}")
            
            # Démarrer les hotkeys dans un thread séparé
            hotkey_thread = threading.Thread(target=hotkey_listener, daemon=True)
            hotkey_thread.start()
            
        except ImportError:
            self.log_result("⚠️ Module keyboard non disponible - utilisez les boutons")
    
    def capture_around_mouse(self):
        """Capture une zone autour de la position actuelle de la souris (comme F9)."""
        try:
            # Masquer temporairement
            self.root.withdraw()
            self.root.after(300)
            
            # Position de la souris
            mx, my = pyautogui.position()
            
            # Zone large autour de la souris (comme pour F9)
            width, height = 800, 600
            left = max(0, mx - width // 2)
            top = max(0, my - height // 2)
            
            # Capture
            self.screenshot = pyautogui.screenshot(region=(left, top, width, height))
            
            # Stocker la position de la souris relative dans cette capture
            self.mouse_x_in_capture = mx - left
            self.mouse_y_in_capture = my - top
            
            # Remettre la fenêtre
            self.root.deiconify()
            
            self.display_image()
            
            # Ajouter automatiquement des zones pré-définies autour de la souris
            self.add_predefined_zones()
            
            self.log_result(f"🎯 Zone capturée autour souris ({mx}, {my})")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la capture: {e}")
            self.root.deiconify()
    
    def add_predefined_zones(self):
        """Ajoute automatiquement une seule grande zone qui capture tout le tooltip."""
        if not hasattr(self, 'mouse_x_in_capture'):
            return
        
        mx, my = self.mouse_x_in_capture, self.mouse_y_in_capture
        
        # Une seule zone adaptée à la taille d'un tooltip
        tooltip_zone = {
            "name": "Tooltip_Complet",
            "x1": mx - 100, "y1": my - 100,
            "x2": mx + 400, "y2": my + 150,
            "width": 500, "height": 250
        }
        self.zones.append(tooltip_zone)
        
        self.update_zones_list()
        self.redraw_zones()
        self.log_result("✅ Zone automatique ajoutée (Tooltip complet)")

    def take_screenshot(self):
        """Prend une capture d'écran."""
        try:
            # Masquer la fenêtre temporairement
            self.root.withdraw()
            self.root.after(500)  # Délai pour masquer
            
            # Capture
            self.screenshot = pyautogui.screenshot()
            
            # Remettre la fenêtre
            self.root.deiconify()
            
            self.display_image()
            self.log_result("📸 Capture d'écran effectuée")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la capture: {e}")
            self.root.deiconify()
    
    def load_image(self):
        """Charge une image depuis un fichier."""
        file_path = filedialog.askopenfilename(
            title="Charger une image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp"), ("Tous", "*.*")]
        )
        if file_path:
            try:
                self.screenshot = Image.open(file_path)
                self.display_image()
                self.log_result(f"📁 Image chargée: {os.path.basename(file_path)}")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors du chargement: {e}")
    
    def display_image(self):
        """Affiche l'image dans le canvas en taille réelle."""
        if not self.screenshot:
            return
            
        # Garder l'image en taille réelle pour plus de précision
        img = self.screenshot.copy()
        
        # Stocker le ratio (1:1 maintenant)
        self.display_ratio = 1.0
        
        self.photo = ImageTk.PhotoImage(img)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        
        # Redessiner les zones existantes
        self.redraw_zones()
    
    def start_draw(self, event):
        """Commence le dessin d'une zone."""
        self.drawing = True
        self.start_x = self.canvas.canvasx(event.x)
        self.start_y = self.canvas.canvasy(event.y)
        self.current_zone = None
    
    def draw_rectangle(self, event):
        """Dessine le rectangle en cours."""
        if not self.drawing:
            return
            
        current_x = self.canvas.canvasx(event.x)
        current_y = self.canvas.canvasy(event.y)
        
        # Supprimer le rectangle temporaire précédent
        if self.current_zone:
            self.canvas.delete(self.current_zone)
        
        # Dessiner le nouveau rectangle
        self.current_zone = self.canvas.create_rectangle(
            self.start_x, self.start_y, current_x, current_y,
            outline="red", width=2, dash=(5, 5)
        )
    
    def end_draw(self, event):
        """Termine le dessin et enregistre la zone."""
        if not self.drawing:
            return
            
        self.drawing = False
        end_x = self.canvas.canvasx(event.x)
        end_y = self.canvas.canvasy(event.y)
        
        # Valider la taille minimale
        if abs(end_x - self.start_x) < 10 or abs(end_y - self.start_y) < 10:
            if self.current_zone:
                self.canvas.delete(self.current_zone)
            return
        
        # Coordonnées directes (affichage 1:1)
        if self.photo:
            real_x1 = int(min(self.start_x, end_x))
            real_y1 = int(min(self.start_y, end_y))
            real_x2 = int(max(self.start_x, end_x))
            real_y2 = int(max(self.start_y, end_y))
            
            # Ajouter la zone
            zone_name = f"Zone_{len(self.zones)+1}"
            zone = {
                "name": zone_name,
                "x1": real_x1, "y1": real_y1, "x2": real_x2, "y2": real_y2,
                "width": real_x2 - real_x1, "height": real_y2 - real_y1,
                "canvas_rect": self.current_zone
            }
            self.zones.append(zone)
            
            # Mettre à jour la liste
            self.update_zones_list()
            self.log_result(f"✅ {zone_name} créée: {zone['width']}x{zone['height']} px")
            
            # Redessiner en vert
            self.canvas.delete(self.current_zone)
            self.canvas.create_rectangle(
                self.start_x, self.start_y, end_x, end_y,
                outline="green", width=2
            )
            
            # Ajouter le label
            center_x = (self.start_x + end_x) / 2
            center_y = (self.start_y + end_y) / 2
            self.canvas.create_text(center_x, center_y, text=zone_name, fill="green", font=("Arial", 10, "bold"))
    
    def redraw_zones(self):
        """Redessine toutes les zones sur le canvas."""
        if not self.photo or not self.zones:
            return
            
        # Affichage 1:1, donc pas de calcul de ratio
        for zone in self.zones:
            x1, y1 = zone["x1"], zone["y1"] 
            x2, y2 = zone["x2"], zone["y2"]
            
            # Dessiner le rectangle
            rect = self.canvas.create_rectangle(x1, y1, x2, y2, outline="green", width=2)
            zone["canvas_rect"] = rect
            
            # Ajouter le label
            center_x = (x1 + x2) / 2
            center_y = (y1 + y2) / 2
            self.canvas.create_text(center_x, center_y, text=zone["name"], fill="green", font=("Arial", 10, "bold"))
    
    def update_zones_list(self):
        """Met à jour la liste des zones."""
        self.zones_listbox.delete(0, tk.END)
        for zone in self.zones:
            text = f"{zone['name']} ({zone['width']}x{zone['height']})"
            self.zones_listbox.insert(tk.END, text)
    
    def test_zone_ocr(self, event=None):
        """Teste l'OCR sur la zone sélectionnée et affiche la zone extraite."""
        selection = self.zones_listbox.curselection()
        if not selection or not self.screenshot:
            messagebox.showwarning("Attention", "Sélectionnez une zone et prenez une capture d'abord.")
            return
            
        zone = self.zones[selection[0]]
        
        try:
            # Extraire la zone de l'image
            zone_img = self.screenshot.crop((zone["x1"], zone["y1"], zone["x2"], zone["y2"]))
            
            # Appliquer le preprocessing
            processed_img = self.apply_preprocessing(zone_img)
            
            # Appliquer l'OCR
            ocr_result = self.apply_ocr(processed_img)
            
            # Analyser spécifiquement pour prix et quantités
            analysis = self.analyze_for_forge(ocr_result, zone["name"])
            
            # Afficher les résultats
            self.log_result(f"\n🔍 Test OCR - {zone['name']}")
            self.log_result(f"📐 Taille: {zone['width']}x{zone['height']} px")
            self.log_result(f"⚙️ Techno: {self.ocr_tech.get()}")
            self.log_result(f"🎨 Preprocessing: {self.preprocessing.get()}")
            self.log_result(f"📝 Texte brut: '{ocr_result}'")
            self.log_result(f"📊 Analyse Forgemagie: {analysis}")
            self.log_result("-" * 50)
            
            # Afficher la zone extraite dans une fenêtre popup
            self.show_zone_preview(zone_img, processed_img, zone["name"], analysis)
            
        except Exception as e:
            self.log_result(f"❌ Erreur OCR: {e}")
    
    def show_zone_preview(self, original_img, processed_img, zone_name, analysis):
        """Affiche la zone extraite dans une fenêtre popup."""
        popup = tk.Toplevel(self.root)
        popup.title(f"Zone extraite: {zone_name}")
        popup.geometry("600x400")
        
        # Frame principal
        main_frame = ttk.Frame(popup, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Titre
        title = ttk.Label(main_frame, text=f"🔍 {zone_name}", font=("Arial", 14, "bold"))
        title.pack(pady=(0, 10))
        
        # Frame pour les images
        images_frame = ttk.Frame(main_frame)
        images_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Redimensionner les images pour l'affichage
        def resize_for_display(img, max_size=200):
            if img.width > max_size or img.height > max_size:
                ratio = min(max_size/img.width, max_size/img.height)
                new_size = (int(img.width * ratio), int(img.height * ratio))
                return img.resize(new_size, Image.LANCZOS)
            return img
        
        # Image originale
        orig_frame = ttk.LabelFrame(images_frame, text="Original", padding=5)
        orig_frame.pack(side=tk.LEFT, padx=5)
        
        orig_resized = resize_for_display(original_img)
        orig_photo = ImageTk.PhotoImage(orig_resized)
        orig_label = tk.Label(orig_frame, image=orig_photo)
        orig_label.image = orig_photo  # Garder une référence
        orig_label.pack()
        
        # Image traitée
        proc_frame = ttk.LabelFrame(images_frame, text="Traitée", padding=5)
        proc_frame.pack(side=tk.LEFT, padx=5)
        
        proc_resized = resize_for_display(processed_img)
        proc_photo = ImageTk.PhotoImage(proc_resized)
        proc_label = tk.Label(proc_frame, image=proc_photo)
        proc_label.image = proc_photo  # Garder une référence
        proc_label.pack()
        
        # Résultats
        results_frame = ttk.LabelFrame(main_frame, text="📊 Résultats Forgemagie", padding=10)
        results_frame.pack(fill=tk.BOTH, expand=True)
        
        results_text = tk.Text(results_frame, height=8, wrap=tk.WORD, font=("Consolas", 10))
        results_text.pack(fill=tk.BOTH, expand=True)
        
        results_text.insert(tk.END, analysis)
        results_text.config(state=tk.DISABLED)
        
        # Centrer la popup
        popup.transient(self.root)
        popup.grab_set()
    
    def apply_preprocessing(self, img):
        """Applique le preprocessing sélectionné."""
        if self.preprocessing.get() == "standard":
            # Preprocessing standard
            img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
            img = img.convert("L")
            img = ImageOps.invert(img)
            img = ImageEnhance.Contrast(img).enhance(2.2)
            
        elif self.preprocessing.get() == "high_contrast":
            # Contraste élevé
            img = img.resize((img.width * 3, img.height * 3), Image.LANCZOS)
            img = img.convert("L")
            img = ImageOps.invert(img)
            img = ImageEnhance.Contrast(img).enhance(3.0)
            img = ImageEnhance.Sharpness(img).enhance(2.0)
            
        elif self.preprocessing.get() == "denoise":
            # Débruitage
            img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
            img = img.convert("L")
            img = img.filter(ImageFilter.MedianFilter(3))
            img = ImageOps.invert(img)
            img = ImageEnhance.Contrast(img).enhance(2.5)
            
        elif self.preprocessing.get() == "binary":
            # Binarisation
            img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
            img = img.convert("L")
            img_array = np.array(img)
            threshold = np.mean(img_array) * 0.8
            img_array = np.where(img_array > threshold, 255, 0)
            img = Image.fromarray(img_array.astype(np.uint8))
        
        return img
    
    def apply_ocr(self, img):
        """Applique la technologie OCR sélectionnée."""
        if self.ocr_tech.get() == "tesseract":
            # Tesseract classique
            configs = [r"--oem 3 --psm 6", r"--oem 3 --psm 7", r"--oem 3 --psm 8", r"--oem 3 --psm 13"]
            for config in configs:
                try:
                    result = pytesseract.image_to_string(img, lang="fra", config=config)
                    if result.strip():
                        return result.strip()
                except Exception:
                    continue
            return ""
            
        elif self.ocr_tech.get() == "opencv":
            # OpenCV + Tesseract
            img_cv = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
            gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
            
            # Techniques OpenCV
            # 1. Gaussian blur + threshold
            blur = cv2.GaussianBlur(gray, (5, 5), 0)
            _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # 2. Morphological operations
            kernel = np.ones((2, 2), np.uint8)
            processed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            
            # OCR avec image traitée
            result = pytesseract.image_to_string(processed, lang="fra", config=r"--oem 3 --psm 6")
            return result.strip()
            
        elif self.ocr_tech.get() == "easyocr":
            # EasyOCR (si disponible)
            try:
                import easyocr
                reader = easyocr.Reader(['fr', 'en'])
                results = reader.readtext(np.array(img))
                return " ".join([result[1] for result in results])
            except ImportError:
                return "EasyOCR non installé (pip install easyocr)"
            except Exception as e:
                return f"Erreur EasyOCR: {e}"
        
        return ""
    
    def analyze_for_forge(self, text, zone_name):
        """Analyse spécifique pour Forgemagie: prix du lot et quantités de ressources."""
        if not text:
            return "❌ Aucun texte détecté"
        
        analysis = []
        
        # === DÉTECTION DES PRIX ET LOTS ===
        price_patterns = [
            r'(\d{1,3}(?:\s\d{3})+)\s*[Kk]',  # Format "141 255 K"
            r'(\d{1,3}(?:\s\d{3})*)\s*[Kk]',  # Format "15695 K" ou "64 K"
            r'(\d+)\s*[Kk]',                  # Format simple "123K"
            r'(?:PRIX|LOT)\s+.*?(\d{1,3}(?:\s\d{3})+)',  # "PRIX MOYEN 26 962" ou "LOT 404 430"
            r'(\d{1,3}(?:\s\d{3})+)',         # Grands nombres avec espaces (fallback)
            r'(\d{4,})',                      # Nombres de 4+ chiffres
        ]
        
        # Détecter si c'est un lot
        text_upper = text.upper()
        is_lot = "LOT" in text_upper
        
        detected_prices = []
        lot_quantity = None
        
        lines = text.split('\n')
        
        for line in lines:
            line_upper = line.upper()
            
            # Ignorer les lignes avec poids
            if "POIDS" in line_upper or "PODS" in line_upper:
                continue
            
            # Détecter la quantité du lot (ex: "LOT 15")
            # Mais ignorer les grands nombres qui sont des prix (ex: "LOT 404 430")
            if "LOT" in line_upper:
                lot_matches = re.findall(r'LOT\s*(\d+)', line_upper)
                for match in lot_matches:
                    potential_qty = int(match)
                    # Si c'est un petit nombre (< 100), c'est probablement la quantité
                    # Si c'est un grand nombre, c'est probablement un prix
                    if potential_qty < 100 and lot_quantity is None:
                        lot_quantity = potential_qty
                        break
                
            # Tester chaque pattern pour les prix
            for pattern in price_patterns:
                matches = re.findall(pattern, line)
                for match in matches:
                    try:
                        clean_num = re.sub(r"[^\d]", "", match)
                        if clean_num:
                            price = int(clean_num)
                            if 1 <= price <= 999999:
                                confidence = 50
                                
                                # Identifier le type de prix
                                price_type = "inconnu"
                                if "PRIX" in line_upper and "MOYEN" in line_upper:
                                    price_type = "prix_moyen"
                                    confidence += 30
                                elif "LOT" in line_upper and price > 10000:  # Grand nombre après LOT = prix total
                                    price_type = "prix_lot"
                                    confidence += 40
                                elif "MOYEN" in line_upper:
                                    price_type = "prix_moyen"
                                    confidence += 20
                                
                                if "K" in line_upper:
                                    confidence += 10
                                
                                detected_prices.append((price, confidence, line.strip(), price_type))
                    except ValueError:
                        continue
        
                # Analyser les prix détectés - LOGIQUE SIMPLIFIÉE
        prix_lot = None
        prix_moyen = None

        if detected_prices:
            # Trier par prix décroissant
            sorted_by_price = sorted(detected_prices, key=lambda x: x[0], reverse=True)
            
            # Logique simple : plus grand nombre = prix total, plus petit = prix unitaire
            if len(sorted_by_price) >= 2:
                prix_lot = (sorted_by_price[0][0], sorted_by_price[0][1], sorted_by_price[0][2])  # Le plus grand
                prix_moyen = (sorted_by_price[-1][0], sorted_by_price[-1][1], sorted_by_price[-1][2])  # Le plus petit
            elif len(sorted_by_price) == 1:
                # Un seul prix détecté
                prix_moyen = (sorted_by_price[0][0], sorted_by_price[0][1], sorted_by_price[0][2])
        
        # Affichage des résultats
        if is_lot:
            analysis.append("🏷️ DÉTECTION: LOT identifié")
            if lot_quantity:
                analysis.append(f"📦 QUANTITÉ LOT: {lot_quantity}")
        else:
            analysis.append("🏷️ DÉTECTION: Item unitaire")
        
        if prix_lot:
            analysis.append(f"💰 PRIX LOT: {prix_lot[0]:,} K (conf: {prix_lot[1]}%)".replace(',', ' '))
            analysis.append(f"   └─ Source: '{prix_lot[2]}'")
        
        if prix_moyen:
            analysis.append(f"💵 PRIX MOYEN: {prix_moyen[0]:,} K (conf: {prix_moyen[1]}%)".replace(',', ' '))
            analysis.append(f"   └─ Source: '{prix_moyen[2]}'")
        
        # === CALCUL INTELLIGENT DE LA QUANTITÉ ===
        if prix_lot and prix_moyen:
            calculated_quantity = prix_lot[0] / prix_moyen[0]
            is_integer = abs(calculated_quantity - round(calculated_quantity)) < 0.01
            
            analysis.append(f"\n🧮 CALCUL QUANTITÉ:")
            analysis.append(f"   • {prix_lot[0]:,} ÷ {prix_moyen[0]:,} = {calculated_quantity:.2f}".replace(',', ' '))
            
            if is_integer:
                quantity = round(calculated_quantity)
                analysis.append(f"   ✅ QUANTITÉ: {quantity} (nombre entier)")

                # Vérifier cohérence avec LOT détecté
                if lot_quantity and lot_quantity != quantity:
                    analysis.append(f"   ⚠️ INCOHÉRENCE: LOT dit {lot_quantity}, calcul dit {quantity}")
                elif lot_quantity and lot_quantity == quantity:
                    analysis.append(f"   🎯 COHÉRENCE: LOT {lot_quantity} = calcul {quantity}")
                
                analysis.append(f"   💰 À AJOUTER: {prix_lot[0]:,} K (prix total du lot)".replace(',', ' '))
            else:
                analysis.append(f"   ❌ ERREUR: {calculated_quantity:.2f} n'est pas un nombre entier")
                analysis.append(f"   💡 Vérifiez la détection des prix")
        
        elif detected_prices:
            best_price = detected_prices[0]
            analysis.append(f"💰 PRIX DÉTECTÉ: {best_price[0]:,} K (conf: {best_price[1]}%)".replace(',', ' '))
            analysis.append(f"   └─ Source: '{best_price[2]}'")
            if is_lot:
                analysis.append("   ⚠️ Prix lot détecté mais pas de prix unitaire pour calculer la quantité")
        else:
            analysis.append("💰 PRIX: ❌ Non détecté")
        
        # === DÉTECTION DES QUANTITÉS ===
        quantity_patterns = [
            r'^(\d{1,3})\s+([A-Za-zÀ-ÿ\s]{3,})',  # "35 Ressource Name"
            r'(\d{1,3})x\s*([A-Za-zÀ-ÿ\s]{3,})',  # "35x Ressource"
            r'(\d{1,3})\s*x\s*([A-Za-zÀ-ÿ\s]{3,})',  # "35 x Ressource"
        ]
        
        detected_resources = []
        
        for line in lines:
            line = line.strip()
            if len(line) < 3:
                continue
                
            for pattern in quantity_patterns:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    quantity = int(match.group(1))
                    resource_name = match.group(2).strip()
                    
                    # Filtrer les faux positifs évidents
                    if (1 <= quantity <= 999 and 
                        len(resource_name) >= 3 and 
                        not any(word in resource_name.lower() for word in ['prix', 'lot', 'poid', 'kg', 'kama', 'poids'])):
                        
                        detected_resources.append((quantity, resource_name, line.strip()))
                        break  # Pattern trouvé, passer à la ligne suivante
        
        # Afficher les ressources
        if detected_resources:
            analysis.append(f"\n📦 RESSOURCES ({len(detected_resources)}):")
            for qty, name, source in detected_resources:
                analysis.append(f"   • {qty}x {name}")
                analysis.append(f"     └─ Source: '{source}'")
        else:
            analysis.append("\n📦 RESSOURCES: ❌ Non détectées")
        
        # === CALCUL PRIX UNITAIRE ===
        if detected_prices and detected_resources:
            total_resources = sum(qty for qty, _, _ in detected_resources)
            price_per_unit = detected_prices[0][0] / total_resources
            analysis.append(f"\n🧮 CALCUL:")
            analysis.append(f"   • Prix total: {detected_prices[0][0]:,} K".replace(',', ' '))
            analysis.append(f"   • Total ressources: {total_resources}")
            analysis.append(f"   • Prix par unité: {price_per_unit:.1f} K")
        
        # === RECOMMANDATIONS ===
        analysis.append(f"\n💡 RECOMMANDATIONS:")
        if "Prix_Auto" in zone_name:
            analysis.append("   • Zone optimisée pour les prix")
            if not detected_prices:
                analysis.append("   • Essayez preprocessing 'Contraste élevé'")
        elif "Quantités_Auto" in zone_name:
            analysis.append("   • Zone optimisée pour les quantités")
            if not detected_resources:
                analysis.append("   • Essayez preprocessing 'Débruitage'")
        
        return "\n".join(analysis)
    
    def analyze_ocr_result(self, text):
        """Analyse le résultat OCR pour extraire des informations."""
        if not text:
            return "❌ Aucun texte détecté"
        
        analysis = []
        
        # Rechercher des prix
        price_patterns = [
            r'(\d{1,3}(?:\s\d{3})*)\s*[Kk]',  # Format "123 456 K"
            r'(\d+)\s*[Kk]',  # Format "123K"
            r'(\d{1,3}(?:\s\d{3})+)',  # Grands nombres avec espaces
            r'(\d+)'  # Nombres simples
        ]
        
        for pattern in price_patterns:
            matches = re.findall(pattern, text)
            if matches:
                for match in matches:
                    try:
                        num = int(match.replace(' ', ''))
                        if 1 <= num <= 999999:
                            analysis.append(f"💰 Prix possible: {num:,} K".replace(',', ' '))
                    except ValueError:
                        pass
        
        # Rechercher des quantités
        qty_pattern = r'(\d{1,3})\s+([A-Za-zÀ-ÿ]{3,})'
        qty_matches = re.findall(qty_pattern, text)
        for qty, item in qty_matches:
            if 1 <= int(qty) <= 999:
                analysis.append(f"📦 Quantité: {qty}x {item}")
        
        # Rechercher des mots-clés
        keywords = ['prix', 'lot', 'moyen', 'unité', 'kama']
        found_keywords = [kw for kw in keywords if kw.lower() in text.lower()]
        if found_keywords:
            analysis.append(f"🔑 Mots-clés: {', '.join(found_keywords)}")
        
        if not analysis:
            analysis.append("ℹ️ Texte détecté mais pas d'éléments reconnus")
        
        return " | ".join(analysis)
    
    def clear_zones(self):
        """Efface toutes les zones."""
        if messagebox.askyesno("Confirmation", "Effacer toutes les zones ?"):
            self.zones.clear()
            self.update_zones_list()
            if self.canvas:
                self.canvas.delete("all")
                if self.photo:
                    self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)
            self.log_result("🗑️ Toutes les zones effacées")
    
    def delete_zone(self):
        """Supprime la zone sélectionnée."""
        selection = self.zones_listbox.curselection()
        if not selection:
            messagebox.showwarning("Attention", "Sélectionnez une zone à supprimer.")
            return
        
        zone = self.zones[selection[0]]
        self.zones.remove(zone)
        self.update_zones_list()
        
        # Redessiner l'image
        self.display_image()
        self.log_result(f"❌ {zone['name']} supprimée")
    
    def save_config(self):
        """Sauvegarde la configuration des zones."""
        if not self.zones:
            messagebox.showwarning("Attention", "Aucune zone à sauvegarder.")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="Sauvegarder la configuration",
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("Tous", "*.*")]
        )
        
        if file_path:
            try:
                import json
                config = {
                    "timestamp": datetime.now().isoformat(),
                    "zones": [
                        {k: v for k, v in zone.items() if k != "canvas_rect"}
                        for zone in self.zones
                    ]
                }
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
                
                self.log_result(f"💾 Configuration sauvegardée: {os.path.basename(file_path)}")
                messagebox.showinfo("Succès", "Configuration sauvegardée !")
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la sauvegarde: {e}")
    
    def log_result(self, message):
        """Ajoute un message avec timestamp détaillé au log des résultats et sauvegarde dans un fichier."""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]  # Millisecondes
        formatted_message = f"[{timestamp}] {message}"
        
        # Affichage dans l'interface
        self.results_text.insert(tk.END, formatted_message + "\n")
        self.results_text.see(tk.END)
        
        # Sauvegarde automatique dans un fichier
        try:
            with open("ocr_logs.txt", "a", encoding="utf-8") as f:
                f.write(formatted_message + "\n")
                f.flush()  # Forcer l'écriture immédiate
        except Exception as e:
            print(f"Erreur sauvegarde log: {e}")
        
        # Forcer la mise à jour immédiate
        self.results_text.update_idletasks()
        self.root.update_idletasks()

def main():
    root = tk.Tk()
    app = OCRHelperApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
