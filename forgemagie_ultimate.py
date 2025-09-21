

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Forgemagie Ultimate - Version avec Formule Maîtresse (sans calibration).
"""

import os
import json
import re
import time
import threading
import sys
from datetime import datetime
from tkinter import messagebox, simpledialog
import importlib

import tkinter as tk
import ttkbootstrap as ttk
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
import pyautogui
import pytesseract
import keyboard
try:
    import numpy as np
except Exception:
    np = None

# Emplacement des sauvegardes: à côté de l'exécutable (dist) si packagé
def _get_app_dir() -> str:
    try:
        if getattr(sys, "frozen", False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.abspath(__file__))
    except Exception:
        return os.getcwd()

import config
import brisage_calculator
from auto_learning import auto_learning

# ===========================
# Fenêtre déplaçable
# ===========================
class DraggableToplevel(tk.Toplevel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._drag_start_x = self._drag_start_y = 0
        self.bind("<ButtonPress-1>", self._on_button_press)
        self.bind("<B1-Motion>", self._on_motion)
        for child in self.winfo_children():
            child.bind("<ButtonPress-1>", self._on_button_press)
            child.bind("<B1-Motion>", self._on_motion)

    def _on_button_press(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y

    def _on_motion(self, event):
        x = self.winfo_pointerx() - self._drag_start_x
        y = self.winfo_pointery() - self._drag_start_y
        self.geometry(f"+{x}+{y}")

# ===========================
# Fenêtre de log des calculs
# ===========================
class LogWindow(tk.Toplevel):
    def __init__(self, master, log_text):
        super().__init__(master)
        self.title("📊 Log des Calculs - Forgemagie Ultimate")
        self.resizable(True, True)
        self.geometry("800x600")
        self.attributes("-topmost", True)
        
        # Position initiale (coin supérieur droit)
        try:
            screen_width = self.winfo_screenwidth()
            self.geometry(f"+{screen_width-820}+20")
        except Exception:
            pass
        
        # Frame principal
        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Titre
        title_label = ttk.Label(main_frame, text="📊 Log Complet des Calculs", font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 10))
        
        # Zone de texte avec scrollbar
        text_frame = ttk.Frame(main_frame)
        text_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbar verticale
        scrollbar_y = ttk.Scrollbar(text_frame)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Scrollbar horizontale
        scrollbar_x = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Zone de texte
        self.text_widget = tk.Text(text_frame, wrap=tk.NONE, font=("Courier New", 9),
                                  yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        self.text_widget.pack(fill=tk.BOTH, expand=True)
        
        # Configuration des scrollbars
        scrollbar_y.config(command=self.text_widget.yview)
        scrollbar_x.config(command=self.text_widget.xview)
        
        # Insérer le log
        self.text_widget.insert(tk.END, log_text)
        self.text_widget.see(tk.END)  # Aller à la fin
        
        # Boutons de contrôle
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=(10, 0))
        
        ttk.Button(button_frame, text="🔄 Actualiser", command=self._refresh_log, style="info.TButton").pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="📋 Copier", command=self._copy_to_clipboard, style="success.TButton").pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🗑️ Effacer", command=self._clear_log, style="danger.TButton").pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="💾 Sauvegarder", command=self._save_log, style="warning.TButton").pack(side=tk.LEFT, padx=5)
        
        # Rendre la fenêtre déplaçable
        self.bind("<ButtonPress-1>", self._on_button_press)
        self.bind("<B1-Motion>", self._on_motion)
        title_label.bind("<ButtonPress-1>", self._on_button_press)
        title_label.bind("<B1-Motion>", self._on_motion)
        
        self._drag_start_x = self._drag_start_y = 0
    
    def _on_button_press(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y
    
    def _on_motion(self, event):
        x = self.winfo_pointerx() - self._drag_start_x
        y = self.winfo_pointery() - self._drag_start_y
        self.geometry(f"+{x}+{y}")
    
    def _refresh_log(self):
        """Actualise le log depuis l'application principale."""
        if hasattr(self.master, 'log_text'):
            self.text_widget.delete(1.0, tk.END)
            self.text_widget.insert(tk.END, self.master.log_text)
            self.text_widget.see(tk.END)
    
    def _copy_to_clipboard(self):
        """Copie le contenu du log dans le presse-papiers."""
        try:
            self.clipboard_clear()
            self.clipboard_append(self.text_widget.get(1.0, tk.END))
            messagebox.showinfo("Copié", "Log copié dans le presse-papiers !", parent=self)
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de copier : {e}", parent=self)
    
    def _clear_log(self):
        """Efface le contenu du log."""
        if messagebox.askyesno("Confirmation", "Voulez-vous vraiment effacer tout le log ?", parent=self):
            self.text_widget.delete(1.0, tk.END)
    
    def _save_log(self):
        """Sauvegarde le log dans un fichier."""
        try:
            from tkinter import filedialog
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Fichiers texte", "*.txt"), ("Tous les fichiers", "*.*")],
                title="Sauvegarder le log"
            )
            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.text_widget.get(1.0, tk.END))
                messagebox.showinfo("Sauvegardé", f"Log sauvegardé dans : {filename}", parent=self)
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de sauvegarder : {e}", parent=self)

# ===========================
# Popup de correction OCR
# ===========================
class OCRCorrectionPopup(tk.Toplevel):
    def __init__(self, master, ocr_text, callback):
        super().__init__(master)
        self.callback = callback
        self.title("Correction Rapide")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        try:
            mx, my = pyautogui.position()
            self.geometry(f"+{mx + 50}+{my + 150}")
        except Exception: pass
        frm = ttk.Frame(self, padding=10)
        frm.pack()
        ttk.Label(frm, text="Prix Détecté :").pack()
        try: formatted_text = f"{int(ocr_text):,}".replace(",", " ")
        except (ValueError, TypeError): formatted_text = ocr_text
        self.var = tk.StringVar(value=formatted_text)
        self.entry = ttk.Entry(frm, textvariable=self.var, font=("Arial", 14), justify="center")
        self.entry.pack(pady=6)
        self.entry.focus_set()
        self.entry.selection_range(0, tk.END)
        self.entry.bind("<Return>", self._on_validate)
        self.bind("<Return>", self._on_validate)
        btns = ttk.Frame(frm)
        btns.pack(pady=5)
        ttk.Button(btns, text="Suppr. Début", command=self._remove_first).pack(side=tk.LEFT, padx=4)
        ttk.Button(btns, text="Suppr. Fin", command=self._remove_last).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm, text="✅ Valider", command=self._on_validate, style="success.TButton").pack(fill="x", pady=6)
        self.transient(master)
        self.grab_set()
        self.wait_window()

    def _remove_first(self):
        s = self.var.get()
        if s: self.var.set(s[1:])

    def _remove_last(self):
        s = self.var.get()
        if s: self.var.set(s[:-1])

    def _on_validate(self, event=None):
        try:
            cleaned_value = self.var.get().replace(" ", "")
            val = int(cleaned_value)
            self.callback(val)
            self.destroy()
        except Exception: messagebox.showerror("Erreur", "Valeur invalide.", parent=self)

# ===========================
# Popup de Bilan Final
# ===========================
class BilanFinalPopup(tk.Toplevel):
    def __init__(self, master, current_data, callback):
        super().__init__(master)
        self.callback = callback
        self.current_data = current_data
        
        self.title("📊 Bilan Final de Session")
        self.geometry("500x650")
        self.configure(bg="#f8f9fa")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        
        # Centrer sur l'écran
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.winfo_screenheight() // 2) - (650 // 2)
        self.geometry(f"500x650+{x}+{y}")
        
        self._create_widgets()
        self.transient(master)
        self.grab_set()
        
    def _create_widgets(self):
        # En-tête
        header = tk.Frame(self, bg="#3498db", height=80)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        title = tk.Label(header, text="📊 Bilan Final", 
                        font=("Arial", 18, "bold"), 
                        fg="white", bg="#3498db")
        title.pack(pady=20)
        
        # Corps principal
        main_frame = tk.Frame(self, bg="#f8f9fa", padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Section d'information sur les données récupérées
        if self.current_data:
            info_frame = tk.Frame(main_frame, bg="#e8f6f3", relief=tk.FLAT, bd=1)
            info_frame.pack(fill=tk.X, pady=(0, 15))
            
            info_label = tk.Label(info_frame, text="✅ Données récupérées automatiquement de l'interface :", 
                                font=("Arial", 10, "bold"), bg="#e8f6f3", fg="#27ae60")
            info_label.pack(anchor="w", padx=10, pady=(5, 0))
            
            recovered_items = []
            if self.current_data.get('coeff_initial'): recovered_items.append("Coefficient départ")
            if self.current_data.get('coeff_final'): recovered_items.append("Coefficient final") 
            if self.current_data.get('cout_ressources'): recovered_items.append("Coût ressources")
            if self.current_data.get('valeur_runes'): recovered_items.append("Valeur runes")
            if self.current_data.get('nb_objets'): recovered_items.append("Nombre objets")
            
            if recovered_items:
                items_text = " • ".join(recovered_items)
                items_label = tk.Label(info_frame, text=f"📋 {items_text}", 
                                     font=("Arial", 9), bg="#e8f6f3", fg="#2c3e50")
                items_label.pack(anchor="w", padx=20, pady=(0, 5))
        
        # Dictionnaire pour stocker les variables
        self.vars = {}
        
        # Champs du bilan avec auto-remplissage intelligent
        fields = [
            ("🎯 Coefficient de départ (%)", "coeff_initial", 
             self.current_data.get('coeff_initial', '')),
            ("🏁 Coefficient final (%)", "coeff_final", 
             self.current_data.get('coeff_final', '')),
            ("💰 Coût total ressources (K)", "cout_ressources", 
             str(int(self.current_data.get('cout_ressources', 0)/1000)) if self.current_data.get('cout_ressources', 0) > 0 else ''),
            ("💎 Valeur totale runes (K)", "valeur_runes", 
             str(int(self.current_data.get('valeur_runes', 0)/1000)) if self.current_data.get('valeur_runes', 0) > 0 else ''),
            ("📦 Nombre d'objets brisés", "nb_objets", 
             self.current_data.get('nb_objets', '')),
        ]
        
        for i, (label_text, var_name, default_value) in enumerate(fields):
            # Frame pour chaque champ
            field_frame = tk.Frame(main_frame, bg="#f8f9fa")
            field_frame.pack(fill=tk.X, pady=8)
            
            # Label
            label = tk.Label(field_frame, text=label_text, 
                           font=("Arial", 11, "bold"), 
                           bg="#f8f9fa", fg="#2c3e50")
            label.pack(anchor="w")
            
            # Entry
            var = tk.StringVar(value=str(default_value))
            self.vars[var_name] = var
            
            entry = tk.Entry(field_frame, textvariable=var, 
                           font=("Arial", 12), relief=tk.FLAT, 
                           bg="white", fg="#2c3e50", bd=1)
            entry.pack(fill=tk.X, pady=(5, 0), ipady=8)
            entry.bind("<Return>", lambda e: self._validate_and_save())
            
            # Liaison spéciale pour le nombre d'objets - déclenche le calcul automatique
            if var_name == "nb_objets":
                var.trace_add("write", self._update_cout_from_nb_objets)
            
            # Ajouter tooltips explicatifs pour chaque champ
            tooltips = {
                "coeff_initial": "🎯 Coefficient de Départ\nLe coefficient de brisage\nau début de ta session",
                "coeff_final": "🏁 Coefficient Final\nLe coefficient de brisage\naprès avoir tout brisé",
                "cout_ressources": "💰 Coût des Ressources\nArgent dépensé pour acheter\ntoutes les ressources",
                "valeur_runes": "💎 Valeur des Runes\nArgent récupéré en vendant\ntoutes les runes obtenues",
                "nb_objets": "📦 Objets Brisés\nNombre total d'items\nque tu as brisés"
            }
            
            if var_name in tooltips:
                create_tooltip(entry, tooltips[var_name])
                create_tooltip(label, tooltips[var_name])
            
            # Premier champ reçoit le focus
            if i == 0:
                entry.focus_set()
        
        # Section Calculatrice de Ressources
        calc_separator = tk.Frame(main_frame, height=1, bg="#bdc3c7")
        calc_separator.pack(fill=tk.X, pady=15)
        
        calc_label = tk.Label(main_frame, text="🧮 Calculatrice Ressources", 
                             font=("Arial", 12, "bold"), 
                             bg="#f8f9fa", fg="#e67e22")
        calc_label.pack(anchor="w")
        
        # Frame pour la calculatrice
        calc_frame = tk.Frame(main_frame, bg="#fff3cd", relief=tk.FLAT, bd=1)
        calc_frame.pack(fill=tk.X, pady=(5, 15))
        
        # Instructions
        instructions = tk.Label(calc_frame, 
                               text="💡 Calcul automatique : Quantité × Prix unitaire = Prix total", 
                               font=("Arial", 9), 
                               bg="#fff3cd", fg="#856404")
        instructions.pack(anchor="w", padx=10, pady=(5, 0))
        
        # Ligne de calcul
        calc_line_frame = tk.Frame(calc_frame, bg="#fff3cd")
        calc_line_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Quantité (lot) - Auto-remplissage si disponible
        tk.Label(calc_line_frame, text="📦 Lot:", font=("Arial", 10, "bold"), 
                bg="#fff3cd", fg="#856404").pack(side=tk.LEFT)
        
        self.calc_quantity_var = tk.StringVar()
        # Auto-remplir avec le nombre d'objets si disponible
        if self.current_data.get('nb_objets'):
            self.calc_quantity_var.set(str(self.current_data.get('nb_objets')))
        
        quantity_entry = tk.Entry(calc_line_frame, textvariable=self.calc_quantity_var, 
                                 width=8, font=("Arial", 10), relief=tk.FLAT, bd=1)
        quantity_entry.pack(side=tk.LEFT, padx=(5, 15))
        create_tooltip(quantity_entry, "📦 Quantité/Lot\nNombre d'unités\npar craft")
        
        # Prix unitaire - Auto-remplissage si disponible
        tk.Label(calc_line_frame, text="💰 Prix unitaire:", font=("Arial", 10, "bold"), 
                bg="#fff3cd", fg="#856404").pack(side=tk.LEFT)
        
        self.calc_unit_price_var = tk.StringVar()
        # Auto-remplir avec le prix unitaire calculé si disponible
        if self.current_data.get('cout_ressources') and self.current_data.get('nb_objets'):
            cout_total = self.current_data.get('cout_ressources')
            nb_objets = self.current_data.get('nb_objets')
            if nb_objets > 0:
                prix_unitaire = cout_total / nb_objets / 1000  # Convertir en K
                self.calc_unit_price_var.set(f"{prix_unitaire:.0f}")
        
        unit_price_entry = tk.Entry(calc_line_frame, textvariable=self.calc_unit_price_var, 
                                   width=12, font=("Arial", 10), relief=tk.FLAT, bd=1)
        unit_price_entry.pack(side=tk.LEFT, padx=(5, 15))
        create_tooltip(unit_price_entry, "💰 Prix Unitaire (K)\nPrix pour 1 unité\nen kamas")
        
        # Bouton calculer
        calc_btn = tk.Button(calc_line_frame, text="🧮 Calculer", 
                            command=self._calculate_total_cost,
                            font=("Arial", 10, "bold"), bg="#ffc107", fg="#212529",
                            relief=tk.FLAT, padx=10, pady=2)
        calc_btn.pack(side=tk.LEFT, padx=5)
        create_tooltip(calc_btn, "🧮 Calcul Auto\nCalcule et remplit\nautomatiquement\nle coût total")
        
        # Résultat du calcul
        self.calc_result_label = tk.Label(calc_frame, text="💡 Saisissez quantité et prix pour calculer", 
                                         font=("Arial", 10), bg="#fff3cd", fg="#856404")
        self.calc_result_label.pack(anchor="w", padx=10, pady=(0, 5))
        
        # Bind pour calcul automatique en temps réel
        self.calc_quantity_var.trace_add("write", self._update_calc_preview)
        self.calc_unit_price_var.trace_add("write", self._update_calc_preview)
        
        # Déclencher le calcul automatique si les données sont disponibles
        if self.calc_quantity_var.get() and self.calc_unit_price_var.get():
            self.after(100, self._calculate_total_cost)  # Délai pour laisser l'interface se charger
        
        # Résultats automatiques (calculés dynamiquement)
        separator = tk.Frame(main_frame, height=2, bg="#bdc3c7")
        separator.pack(fill=tk.X, pady=20)
        
        auto_label = tk.Label(main_frame, text="📊 Calculs Automatiques", 
                             font=("Arial", 12, "bold"), 
                             bg="#f8f9fa", fg="#8e44ad")
        auto_label.pack(anchor="w")
        
        self.profit_auto_label = tk.Label(main_frame, text="💰 Profit Net : —", 
                                         font=("Arial", 11), 
                                         bg="#f8f9fa", fg="#27ae60")
        self.profit_auto_label.pack(anchor="w", pady=2)
        
        # Affichage du temps détecté
        temps_session = self.current_data.get('temps_session', 0)
        temps_simulation = self.current_data.get('temps_simulation', 0)
        
        if temps_simulation > 0:
            temps_text = f"⏱️ Temps Simulation : {temps_simulation:.1f} min (auto-détecté)"
        elif temps_session > 0:
            temps_text = f"⏱️ Temps Session : {temps_session:.1f} min (auto-détecté)"
        else:
            temps_text = "⏱️ Temps : Non disponible"
            
        self.temps_auto_label = tk.Label(main_frame, text=temps_text, 
                                        font=("Arial", 11), 
                                        bg="#f8f9fa", fg="#3498db")
        self.temps_auto_label.pack(anchor="w", pady=2)
        
        self.rentabilite_auto_label = tk.Label(main_frame, text="📈 Rentabilité : —", 
                                              font=("Arial", 11), 
                                              bg="#f8f9fa", fg="#e67e22")
        self.rentabilite_auto_label.pack(anchor="w", pady=2)
        
        # Bind pour calculs automatiques
        for var in self.vars.values():
            var.trace_add("write", self._update_auto_calculations)
        
        # Boutons
        button_frame = tk.Frame(main_frame, bg="#f8f9fa")
        button_frame.pack(fill=tk.X, pady=20)
        
        cancel_btn = tk.Button(button_frame, text="❌ Annuler", 
                              command=self.destroy,
                              font=("Arial", 11), bg="#e74c3c", fg="white",
                              relief=tk.FLAT, padx=20, pady=10)
        cancel_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        save_btn = tk.Button(button_frame, text="✅ Enregistrer", 
                            command=self._validate_and_save,
                            font=("Arial", 11, "bold"), bg="#27ae60", fg="white",
                            relief=tk.FLAT, padx=20, pady=10)
        save_btn.pack(side=tk.RIGHT)
        
        self.bind("<Return>", lambda e: self._validate_and_save())
        self.bind("<Escape>", lambda e: self.destroy())
        
    def _update_auto_calculations(self, *args):
        """Met à jour les calculs automatiques en temps réel"""
        try:
            cout = float(self.vars['cout_ressources'].get() or 0)
            valeur = float(self.vars['valeur_runes'].get() or 0)
            
            profit = valeur - cout
            
            # Mise à jour des labels
            if profit >= 0:
                self.profit_auto_label.config(text=f"💰 Profit Net : +{profit:,.0f} K", fg="#27ae60")
            else:
                self.profit_auto_label.config(text=f"💰 Profit Net : {profit:,.0f} K", fg="#e74c3c")
                
            # Estimatoin rentabilité (avec temps fictif de 60min si pas de données)
            if profit != 0:
                rentabilite_estimee = profit  # par session, on ne connaît pas encore le temps exact
                self.rentabilite_auto_label.config(text=f"📈 Rentabilité estimée : {rentabilite_estimee:,.0f} K/session")
            else:
                self.rentabilite_auto_label.config(text="📈 Rentabilité : —")
                
        except ValueError:
            self.profit_auto_label.config(text="💰 Profit Net : —", fg="#95a5a6")
            self.rentabilite_auto_label.config(text="📈 Rentabilité : —", fg="#95a5a6")
    
    def _update_calc_preview(self, *args):
        """Met à jour l'aperçu du calcul en temps réel"""
        try:
            quantity = float(self.calc_quantity_var.get() or 0)
            unit_price = float(self.calc_unit_price_var.get() or 0)
            
            if quantity > 0 and unit_price > 0:
                total = quantity * unit_price
                self.calc_result_label.config(
                    text=f"📊 Résultat : {quantity:,.0f} × {unit_price:,.0f} = {total:,.0f} K",
                    fg="#28a745"
                )
            else:
                self.calc_result_label.config(
                    text="💡 Saisissez quantité et prix pour calculer",
                    fg="#856404"
                )
        except ValueError:
            self.calc_result_label.config(
                text="⚠️ Valeurs invalides (nombres uniquement)",
                fg="#dc3545"
            )
    
    def _calculate_total_cost(self):
        """Calcule le coût total et l'insère dans le champ approprié"""
        try:
            quantity = float(self.calc_quantity_var.get() or 0)
            unit_price = float(self.calc_unit_price_var.get() or 0)
            
            if quantity <= 0:
                messagebox.showwarning("Erreur", "La quantité doit être supérieure à 0", parent=self)
                return
                
            if unit_price <= 0:
                messagebox.showwarning("Erreur", "Le prix unitaire doit être supérieur à 0", parent=self)
                return
            
            total_cost = quantity * unit_price
            
            # Insérer le résultat dans le champ "Coût total ressources"
            self.vars['cout_ressources'].set(f"{total_cost:.0f}")
            
            # Mise à jour du label de résultat avec confirmation
            self.calc_result_label.config(
                text=f"✅ {quantity:,.0f} × {unit_price:,.0f} = {total_cost:,.0f} K → Coût inséré !",
                fg="#28a745"
            )
            
            # Auto-trigger des calculs automatiques
            self._update_auto_calculations()
            
            # Notification toast
            SmartToastNotification(self, 
                                 f"Coût calculé : {total_cost:,.0f} K", 
                                 "success", 
                                 duration=2000)
            
        except ValueError:
            messagebox.showerror("Erreur", "Veuillez saisir des nombres valides", parent=self)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du calcul :\n{e}", parent=self)
    
    def _update_cout_from_nb_objets(self, *args):
        """Met à jour automatiquement le coût total des ressources quand le nombre d'objets change"""
        try:
            # Récupérer le nombre d'objets saisi
            nb_objets_str = self.vars['nb_objets'].get().strip()
            if not nb_objets_str:
                return
            
            nb_objets = int(nb_objets_str)
            if nb_objets <= 0:
                return
            
            # Essayer d'abord de récupérer le prix unitaire de la calculatrice
            prix_unitaire = None
            prix_unitaire_str = self.calc_unit_price_var.get().strip()
            if prix_unitaire_str:
                try:
                    prix_unitaire = float(prix_unitaire_str)
                except ValueError:
                    pass
            
            # Si pas de prix unitaire dans la calculatrice, calculer à partir des données initiales
            if not prix_unitaire or prix_unitaire <= 0:
                if self.current_data.get('cout_ressources') and self.current_data.get('nb_objets'):
                    cout_total_initial = self.current_data.get('cout_ressources')
                    nb_objets_initial = self.current_data.get('nb_objets')
                    if nb_objets_initial > 0:
                        prix_unitaire = cout_total_initial / nb_objets_initial / 1000  # Convertir en K
                        # Mettre à jour la calculatrice avec ce prix unitaire
                        self.calc_unit_price_var.set(f"{prix_unitaire:.0f}")
            
            # Si on a un prix unitaire valide, calculer le nouveau coût total
            if prix_unitaire and prix_unitaire > 0:
                cout_total = nb_objets * prix_unitaire * 1000  # Convertir en kamas
                
                # Mettre à jour le champ coût total des ressources
                self.vars['cout_ressources'].set(f"{int(cout_total/1000)}")
                
                # Mettre à jour la calculatrice aussi
                self.calc_quantity_var.set(str(nb_objets))
                
                # Mettre à jour les calculs automatiques
                self._update_auto_calculations()
                
                print(f"🔄 Mise à jour automatique: {nb_objets} × {prix_unitaire} K = {int(cout_total/1000)} K")
            
        except (ValueError, KeyError) as e:
            print(f"❌ Erreur dans _update_cout_from_nb_objets: {e}")
            # Ignorer les erreurs de conversion
            pass
    
    def _validate_and_save(self):
        """Valide les données et appelle le callback"""
        try:
            # Récupérer les valeurs
            bilan_data = {}
            for var_name, var in self.vars.items():
                value = var.get().strip()
                if value:
                    if var_name in ['coeff_initial', 'coeff_final']:
                        bilan_data[var_name] = float(value)
                    elif var_name in ['cout_ressources', 'valeur_runes']:
                        bilan_data[var_name] = float(value)
                    elif var_name == 'nb_objets':
                        bilan_data[var_name] = int(value)
                else:
                    bilan_data[var_name] = 0
            
            # Calculs automatiques
            bilan_data['profit_net'] = bilan_data.get('valeur_runes', 0) - bilan_data.get('cout_ressources', 0)
            bilan_data['timestamp'] = datetime.now().isoformat()
            
            # Utiliser le temps réel de session
            temps_session = self.current_data.get('temps_session', 60)
            temps_simulation = self.current_data.get('temps_simulation', 0)
            
            # Utiliser le temps de simulation si disponible, sinon le temps de session
            bilan_data['temps_session'] = temps_simulation if temps_simulation > 0 else temps_session
            
            if bilan_data['temps_session'] > 0:
                bilan_data['rentabilite_horaire'] = (bilan_data['profit_net'] * 60) / bilan_data['temps_session']
            else:
                bilan_data['rentabilite_horaire'] = 0
            
            # Validation basique
            if bilan_data.get('coeff_initial', 0) <= 0:
                messagebox.showerror("Erreur", "Le coefficient de départ doit être supérieur à 0", parent=self)
                return
                
            if bilan_data.get('nb_objets', 0) <= 0:
                messagebox.showerror("Erreur", "Le nombre d'objets doit être supérieur à 0", parent=self)
                return
            
            # Appeler le callback
            self.callback(bilan_data)
            self.destroy()
            
        except ValueError as e:
            messagebox.showerror("Erreur", f"Valeurs invalides :\n{e}", parent=self)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la validation :\n{e}", parent=self)

# ===========================
# Système de Tooltips Modernes
# ===========================
class ModernToolTip:
    def __init__(self, widget, text, delay=500):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tooltip_window = None
        self.after_id = None
        
        # Bind des événements
        self.widget.bind("<Enter>", self._on_enter)
        self.widget.bind("<Leave>", self._on_leave)
        self.widget.bind("<Motion>", self._on_motion)
    
    def _on_enter(self, event=None):
        """Quand la souris entre dans le widget"""
        self._schedule_tooltip()
    
    def _on_leave(self, event=None):
        """Quand la souris sort du widget"""
        self._cancel_tooltip()
        self._hide_tooltip()
    
    def _on_motion(self, event=None):
        """Quand la souris bouge dans le widget"""
        self._cancel_tooltip()
        self._hide_tooltip()
        self._schedule_tooltip()
    
    def _schedule_tooltip(self):
        """Programme l'affichage du tooltip"""
        self._cancel_tooltip()
        self.after_id = self.widget.after(self.delay, self._show_tooltip)
    
    def _cancel_tooltip(self):
        """Annule l'affichage du tooltip"""
        if self.after_id:
            self.widget.after_cancel(self.after_id)
            self.after_id = None
    
    def _show_tooltip(self):
        """Affiche le tooltip"""
        if self.tooltip_window:
            return
            
        # Créer la fenêtre tooltip
        self.tooltip_window = tk.Toplevel(self.widget)
        self.tooltip_window.wm_overrideredirect(True)
        self.tooltip_window.attributes("-topmost", True)
        
        # Style moderne
        frame = tk.Frame(self.tooltip_window, 
                        bg="#2c3e50", 
                        relief=tk.FLAT, 
                        borderwidth=1)
        frame.pack()
        
        label = tk.Label(frame, 
                        text=self.text,
                        font=("Arial", 9),
                        bg="#2c3e50",
                        fg="white",
                        padx=10,
                        pady=6,
                        justify=tk.LEFT)
        label.pack()
        
        # Positionnement
        self._position_tooltip()
    
    def _position_tooltip(self):
        """Positionne le tooltip près du curseur"""
        try:
            # Position de la souris
            x = self.widget.winfo_pointerx() + 15
            y = self.widget.winfo_pointery() + 10
            
            # Taille de l'écran
            screen_width = self.widget.winfo_screenwidth()
            screen_height = self.widget.winfo_screenheight()
            
            # Taille du tooltip
            self.tooltip_window.update_idletasks()
            tooltip_width = self.tooltip_window.winfo_reqwidth()
            tooltip_height = self.tooltip_window.winfo_reqheight()
            
            # Ajuster si le tooltip sort de l'écran
            if x + tooltip_width > screen_width:
                x = screen_width - tooltip_width - 10
            if y + tooltip_height > screen_height:
                y = y - tooltip_height - 20
            
            self.tooltip_window.wm_geometry(f"+{x}+{y}")
            
        except Exception:
            # Fallback en cas d'erreur
            self.tooltip_window.wm_geometry("+10+10")
    
    def _hide_tooltip(self):
        """Cache le tooltip"""
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None

def create_tooltip(widget, text, delay=500):
    """Fonction helper pour créer facilement un tooltip"""
    return ModernToolTip(widget, text, delay)

# ===========================
# Notification Toast Moderne
# ===========================
class SmartToastNotification(tk.Toplevel):
    def __init__(self, master, message, notification_type="info", duration=4000):
        super().__init__(master)
        self.duration = duration
        
        # Configuration de la fenêtre
        self.overrideredirect(True)  # Pas de bordure
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.0)  # Invisible au début
        
        # Couleurs selon le type
        colors = {
            "success": {"bg": "#27ae60", "fg": "white", "icon": "✅"},
            "warning": {"bg": "#f39c12", "fg": "white", "icon": "⚠️"},
            "error": {"bg": "#e74c3c", "fg": "white", "icon": "❌"},
            "info": {"bg": "#3498db", "fg": "white", "icon": "💡"},
            "achievement": {"bg": "#9b59b6", "fg": "white", "icon": "🏆"}
        }
        
        color_config = colors.get(notification_type, colors["info"])
        
        # Frame principal
        main_frame = tk.Frame(self, bg=color_config["bg"], relief=tk.FLAT, bd=0)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        # Contenu
        content_frame = tk.Frame(main_frame, bg=color_config["bg"])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # Icône + message
        tk.Label(content_frame, text=f"{color_config['icon']} {message}", 
                font=("Arial", 11, "bold"), 
                bg=color_config["bg"], fg=color_config["fg"]).pack()
        
        # Positionnement (coin supérieur droit)
        self.update_idletasks()
        width = self.winfo_reqwidth()
        height = self.winfo_reqheight()
        
        x = master.winfo_screenwidth() - width - 20
        y = 50
        
        self.geometry(f"{width}x{height}+{x}+{y}")
        
        # Animation d'apparition
        self._fade_in()
        
        # Auto-destruction
        self.after(duration, self._fade_out)
        
        # Clic pour fermer
        self.bind("<Button-1>", lambda e: self._fade_out())
        main_frame.bind("<Button-1>", lambda e: self._fade_out())
        content_frame.bind("<Button-1>", lambda e: self._fade_out())
    
    def _fade_in(self):
        """Animation d'apparition"""
        alpha = self.attributes("-alpha")
        if alpha < 0.9:
            self.attributes("-alpha", alpha + 0.1)
            self.after(30, self._fade_in)
    
    def _fade_out(self):
        """Animation de disparition"""
        alpha = self.attributes("-alpha")
        if alpha > 0:
            self.attributes("-alpha", alpha - 0.1)
            self.after(30, self._fade_out)
        else:
            self.destroy()

# ===========================
# Popup de Statistiques de Session
# ===========================
class SessionStatsPopup(tk.Toplevel):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        
        self.title("📊 Dashboard de Session")
        self.geometry("700x500")
        self.configure(bg="#f8f9fa")
        self.resizable(True, True)
        self.attributes("-topmost", True)
        
        # Centrer
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (700 // 2)
        y = (self.winfo_screenheight() // 2) - (500 // 2)
        self.geometry(f"700x500+{x}+{y}")
        
        self._create_widgets()
        self.transient(master)
        
    def _create_widgets(self):
        # En-tête
        header = tk.Frame(self, bg="#8e44ad", height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        title = tk.Label(header, text="📊 Dashboard de Session", 
                        font=("Arial", 16, "bold"), 
                        fg="white", bg="#8e44ad")
        title.pack(pady=15)
        
        # Corps principal avec scroll
        main_frame = tk.Frame(self, bg="#f8f9fa")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # === SECTION PERFORMANCE ===
        perf_frame = self._create_section(main_frame, "🚀 Performance Temps Réel")
        
        session_duration = self.app._get_session_duration_minutes()
        
        stats_data = [
            ("💰 Profit Total", f"{self.app.session_total_profit:,.0f} K", "#27ae60"),
            ("⏱️ Temps Session", f"{session_duration:.1f} min", "#3498db"),
            ("📦 Items Traités", f"{self.app.session_items_crafted}", "#9b59b6"),
            ("🔥 Streak Actuel", f"{self.app.current_streak}", "#e67e22"),
            ("🏆 Meilleur Streak", f"{self.app.best_streak}", "#f39c12"),
            ("📈 Rentabilité", f"{(self.app.session_total_profit * 60 / max(session_duration, 1)):,.0f} K/h", "#2ecc71")
        ]
        
        # Affichage en grid 3x2
        for i, (label, value, color) in enumerate(stats_data):
            row, col = i // 3, i % 3
            
            stat_frame = tk.Frame(perf_frame, bg="white", relief=tk.FLAT, bd=1)
            stat_frame.grid(row=row, column=col, padx=8, pady=8, sticky="ew")
            
            tk.Label(stat_frame, text=label, font=("Arial", 10), 
                    bg="white", fg="#2c3e50").pack(pady=(10, 2))
            tk.Label(stat_frame, text=value, font=("Arial", 14, "bold"), 
                    bg="white", fg=color).pack(pady=(0, 10))
        
        # Configurer les colonnes pour qu'elles s'étendent
        for i in range(3):
            perf_frame.grid_columnconfigure(i, weight=1)
        
        # === SECTION IA ===
        ia_frame = self._create_section(main_frame, "🧠 Intelligence Artificielle")
        
        try:
            total_learning_data = len(auto_learning.load_learning_data())
            accuracy_info = "Données insuffisantes" if total_learning_data < 5 else f"~{min(95, 70 + total_learning_data)}%"
        except:
            total_learning_data = 0
            accuracy_info = "Non disponible"
        
        ia_stats = [
            ("📚 Données d'Apprentissage", f"{total_learning_data} tests", "#3498db"),
            ("🎯 Précision Estimée", accuracy_info, "#27ae60"),
            ("🔧 Zones Optimisées", f"{len([k for k in auto_learning.coefficients.keys() if 'zone_' in k])}", "#9b59b6")
        ]
        
        for i, (label, value, color) in enumerate(ia_stats):
            stat_frame = tk.Frame(ia_frame, bg="white", relief=tk.FLAT, bd=1)
            stat_frame.grid(row=0, column=i, padx=8, pady=8, sticky="ew")
            
            tk.Label(stat_frame, text=label, font=("Arial", 10), 
                    bg="white", fg="#2c3e50").pack(pady=(10, 2))
            tk.Label(stat_frame, text=value, font=("Arial", 12, "bold"), 
                    bg="white", fg=color).pack(pady=(0, 10))
        
        for i in range(3):
            ia_frame.grid_columnconfigure(i, weight=1)
        
        # === SECTION CONSEILS ===
        conseils_frame = self._create_section(main_frame, "💡 Conseils Personnalisés")
        
        conseils = self._generate_smart_tips()
        
        conseils_text = tk.Text(conseils_frame, height=8, wrap=tk.WORD, 
                               font=("Arial", 10), bg="#ecf0f1", fg="#2c3e50",
                               relief=tk.FLAT, padx=15, pady=10)
        conseils_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        conseils_text.insert(tk.END, conseils)
        conseils_text.config(state=tk.DISABLED)
        
        # Boutons
        button_frame = tk.Frame(main_frame, bg="#f8f9fa")
        button_frame.pack(fill=tk.X, pady=20)
        
        tk.Button(button_frame, text="🔄 Actualiser", 
                 command=self._refresh_stats,
                 font=("Arial", 10), bg="#3498db", fg="white",
                 relief=tk.FLAT, padx=15, pady=8).pack(side=tk.LEFT)
        
        tk.Button(button_frame, text="📊 Nouveau Bilan", 
                 command=lambda: [self.destroy(), self.app._show_bilan_final()],
                 font=("Arial", 10), bg="#27ae60", fg="white",
                 relief=tk.FLAT, padx=15, pady=8).pack(side=tk.LEFT, padx=10)
        
        tk.Button(button_frame, text="❌ Fermer", 
                 command=self.destroy,
                 font=("Arial", 10), bg="#e74c3c", fg="white",
                 relief=tk.FLAT, padx=15, pady=8).pack(side=tk.RIGHT)
        
        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<F5>", lambda e: self._refresh_stats())
    
    def _create_section(self, parent, title):
        """Crée une section avec titre"""
        section_frame = tk.Frame(parent, bg="#f8f9fa")
        section_frame.pack(fill=tk.X, pady=(0, 15))
        
        title_label = tk.Label(section_frame, text=title, 
                              font=("Arial", 12, "bold"), 
                              bg="#f8f9fa", fg="#2c3e50")
        title_label.pack(anchor="w", pady=(0, 10))
        
        content_frame = tk.Frame(section_frame, bg="#f8f9fa")
        content_frame.pack(fill=tk.X)
        
        return content_frame
    
    def _generate_smart_tips(self):
        """Génère des conseils personnalisés basés sur les stats"""
        tips = []
        
        # Analyse du profit
        if self.app.session_total_profit > 0:
            tips.append("✅ Excellente session ! Tu es rentable.")
        elif self.app.session_total_profit < -500:
            tips.append("⚠️ Session déficitaire. Considère baisser tes coefficients.")
        else:
            tips.append("💡 Session équilibrée. Continue comme ça !")
        
        # Analyse du streak
        if self.app.current_streak >= 5:
            tips.append(f"🔥 Tu es en feu avec {self.app.current_streak} succès ! C'est le moment de prendre des risques.")
        elif self.app.current_streak == 0 and self.app.session_items_crafted > 0:
            tips.append("💔 Série difficile. Reprends confiance avec des coefficients plus bas.")
        
        # Analyse du temps
        session_time = self.app._get_session_duration_minutes()
        if session_time > 120:  # Plus de 2h
            tips.append("⏰ Longue session ! Pense à faire une pause pour rester concentré.")
        elif session_time < 10 and self.app.session_items_crafted > 0:
            tips.append("⚡ Session efficace ! Bon rythme de travail.")
        
        # Conseils IA
        try:
            learning_data_count = len(auto_learning.load_learning_data())
            if learning_data_count < 5:
                tips.append("🧠 L'IA a besoin de plus de données. Fais quelques bilans pour améliorer la précision !")
            elif learning_data_count >= 20:
                tips.append("🎯 L'IA est bien calibrée ! Les prédictions sont fiables.")
        except:
            pass
        
        if not tips:
            tips.append("🚀 Continue tes sessions pour avoir des conseils personnalisés !")
        
        return "\n\n".join(f"• {tip}" for tip in tips)
    
    def _refresh_stats(self):
        """Actualise les statistiques"""
        self.destroy()
        SessionStatsPopup(self.master, self.app)

# ===========================
# Application principale
# ===========================
class ForgemagieUltimateApp:
    def __init__(self, root: ttk.Window):
        self.master = root
        self.master.title("Dofus - Forgemagie Ultimate (Formule Maîtresse)")
        self.master.protocol("WM_DELETE_WINDOW", self._on_close)
        self.master.resizable(True, True)
        self.master.minsize(850, 600)

        self.simulations, self.current_prices = [], []
        self.current_craft_cost, self.selected_sim_index = 0, None
        self.show_sum_popup_var = tk.BooleanVar(value=True)
        self.is_fav_var = tk.BooleanVar(value=False)  # Variable pour favoris (plus utilisée dans l'UI mais nécessaire pour les sauvegardes)
        self.verification_window = None
        self.log_window = None  # Fenêtre de logs
        self.log_text = ""  # Contenu des logs
        
        # === SYSTÈME DE TIMER SESSION ===
        self.session_start_time = None
        self.session_total_time = 0  # en secondes
        self.session_last_activity = None
        self.session_paused_time = 0  # temps total en pause
        self.session_is_active = False
        
        # === TIMER PAR SIMULATION ===
        self.current_sim_start_time = None
        self.current_sim_paused_time = 0
        self.current_sim_is_active = False
        
        # === STATISTIQUES TEMPS RÉEL ===
        self.session_total_profit = 0
        self.session_items_crafted = 0
        self.current_streak = 0  # Série de succès consécutifs
        self.best_streak = 0
        self.last_result_success = None  # True/False/None
        
        # === SYSTÈME DE NOTIFICATIONS ===
        self.last_notification_time = 0
        self.notification_history = []
        self.notifications_enabled = True
        # Styles modernes (polices et couleurs)
        try:
            self.master.style.configure("Header.TLabel", font=("Segoe UI", 18, "bold"))
            self.master.style.configure("Subheader.TLabel", font=("Segoe UI", 10))
            self.master.style.configure("KPIName.TLabel", font=("Segoe UI", 9))
            self.master.style.configure("KPIValue.Success.TLabel", font=("Segoe UI", 16, "bold"),
                                        foreground=self.master.style.colors.success)
            self.master.style.configure("KPIValue.Danger.TLabel", font=("Segoe UI", 16, "bold"),
                                        foreground=self.master.style.colors.danger)
            self.master.style.configure("KPIValue.Info.TLabel", font=("Segoe UI", 16, "bold"),
                                        foreground=self.master.style.colors.info)
        except Exception:
            pass
        
        # Variables pour la fenêtre de log
        self.log_window = None
        self.log_text = ""
        self.log_text_widget = None
        
        self.sum_popup_last_pos = "+5+5"
        self.main_window_last_pos = "1200x720"

        self._load_config()
        self.master.geometry(self.main_window_last_pos)

        self._build_ui()
        self.sum_popup = None
        self._toggle_sum_popup()

        self._load_simulations()
        self._setup_keyboard_shortcuts()
        threading.Thread(target=self._setup_hotkeys, daemon=True).start()

    def _build_ui(self):
        # En-tête moderne avec panneau de performance
        header = ttk.Frame(self.master, padding=(12, 10))
        header.pack(fill=tk.X)
        
        # Titre principal
        title_frame = ttk.Frame(header)
        title_frame.pack(fill=tk.X)
        
        title = ttk.Label(title_frame, text="Forgemagie Ultimate", style="Header.TLabel")
        title.pack(side=tk.LEFT)
        
        # Panneau de performance temps réel (à droite)
        self.perf_frame = tk.Frame(title_frame, bg="#2c3e50")
        self.perf_frame.pack(side=tk.RIGHT, padx=20)
        
        # KPI temps réel avec tooltips
        self.kpi_profit_label = tk.Label(self.perf_frame, text="💰 +0 K/h", 
                                        font=("Arial", 12, "bold"), 
                                        fg="#27ae60", bg="#2c3e50")
        self.kpi_profit_label.pack(side=tk.LEFT, padx=8)
        create_tooltip(self.kpi_profit_label, "💰 Rentabilité Temps Réel\nCalcule tes gains par heure\nbasé sur ta session actuelle")
        
        self.kpi_streak_label = tk.Label(self.perf_frame, text="🔥 0", 
                                        font=("Arial", 12, "bold"), 
                                        fg="#e67e22", bg="#2c3e50")
        self.kpi_streak_label.pack(side=tk.LEFT, padx=8)
        create_tooltip(self.kpi_streak_label, "🔥 Série de Succès\nNombre de réussites consécutives\nChange de couleur selon performance")
        
        self.kpi_items_label = tk.Label(self.perf_frame, text="📦 0 items", 
                                       font=("Arial", 10), 
                                       fg="#3498db", bg="#2c3e50")
        self.kpi_items_label.pack(side=tk.LEFT, padx=8)
        create_tooltip(self.kpi_items_label, "📦 Items Traités\nNombre total d'objets\nbrisés cette session")
        
        subtitle = ttk.Label(header, text="Simule, calibre et optimise tes brisages en temps réel",
                              style="Subheader.TLabel")
        subtitle.pack(anchor="w")

        # Barre d'actions principale (toolbar)
        toolbar = ttk.Frame(self.master, padding=(10, 4))
        toolbar.pack(fill=tk.X)
        
        btn_new = ttk.Button(toolbar, text="➕ Nouvelle Simulation", command=self.new_simulation, style="primary.TButton", width=22)
        btn_new.pack(side=tk.LEFT, padx=(0,8))
        create_tooltip(btn_new, "➕ Nouvelle Simulation (Ctrl+N)\nCrée une nouvelle simulation\net démarre le timer automatiquement")
        
        btn_save = ttk.Button(toolbar, text="💾 Sauvegarder", command=self.save_simulation, style="success.TButton", width=18)
        btn_save.pack(side=tk.LEFT, padx=8)
        create_tooltip(btn_save, "💾 Sauvegarder (Ctrl+S)\nSauvegarde la simulation actuelle\navec tous ses paramètres")
        
        btn_log = ttk.Button(toolbar, text="📊 Voir Log", command=self.show_log, style="secondary.TButton", width=16)
        btn_log.pack(side=tk.LEFT, padx=8)
        create_tooltip(btn_log, "📊 Voir Log (Ctrl+L)\nAffiche l'historique détaillé\nde toutes les actions")
        
        btn_calc = ttk.Button(toolbar, text="🚀 Calcul (F11)", command=self._prepare_and_lancer_calculateur, style="info.TButton", width=16)
        btn_calc.pack(side=tk.LEFT, padx=8)
        create_tooltip(btn_calc, "🚀 Calcul Optimal (F11)\nCalcule le lot optimal\navec la formule IA calibrée")
        
        btn_bilan = ttk.Button(toolbar, text="📊 Bilan Final", command=self._show_bilan_final, style="warning.TButton", width=16)
        btn_bilan.pack(side=tk.LEFT, padx=8)
        create_tooltip(btn_bilan, "📊 Bilan Final (Ctrl+B)\nEnregistre les résultats réels\net améliore l'IA automatiquement")

        # Panneau KPI moderne avec cartes colorées
        kpi_frame = tk.Frame(self.master, bg="#f8f9fa")
        kpi_frame.pack(fill=tk.X, padx=10, pady=6)
        
        # Fonction pour créer de belles cartes KPI colorées
        def _create_modern_kpi_card(parent, name, color_bg, color_text, icon):
            # Frame principal avec bordure arrondie simulée
            card_outer = tk.Frame(parent, bg="#ffffff", relief=tk.FLAT, bd=0)
            card_outer.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=4)
            
            # Frame interne coloré
            card = tk.Frame(card_outer, bg=color_bg, relief=tk.FLAT, bd=0, padx=15, pady=12)
            card.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
            
            # Icône et nom
            header_frame = tk.Frame(card, bg=color_bg)
            header_frame.pack(fill=tk.X, anchor="w")
            
            icon_label = tk.Label(header_frame, text=icon, font=("Arial", 14), 
                                fg="white", bg=color_bg)
            icon_label.pack(side=tk.LEFT)
            
            name_label = tk.Label(header_frame, text=name, font=("Arial", 9, "bold"), 
                                fg="white", bg=color_bg)
            name_label.pack(side=tk.LEFT, padx=(8, 0))
            
            # Valeur
            value_label = tk.Label(card, text="—", font=("Arial", 16, "bold"), 
                                 fg="white", bg=color_bg, anchor="w")
            value_label.pack(fill=tk.X, pady=(8, 0))
            
            return card_outer, value_label

        # Container pour les 4 cartes
        self.kpi_container = tk.Frame(kpi_frame, bg="#f8f9fa")
        self.kpi_container.pack(fill=tk.X)
        
        # Créer les 4 cartes avec des couleurs modernes
        card1_frame, self.kpi_lot = _create_modern_kpi_card(
            self.kpi_container, "Lot optimal", "#3498db", "white", "📦"
        )
        create_tooltip(card1_frame, "📦 Lot Optimal\nNombre d'objets idéal à acheter\nCalculé par l'IA pour maximiser le profit")
        
        card2_frame, self.kpi_profit = _create_modern_kpi_card(
            self.kpi_container, "Profit lot", "#2ecc71", "white", "💰"
        )
        create_tooltip(card2_frame, "💰 Profit Lot\nBénéfice total estimé du lot optimal\nPrend en compte les coûts et gains")
        
        card3_frame, self.kpi_renta = _create_modern_kpi_card(
            self.kpi_container, "Rentabilité lot", "#e74c3c", "white", "📈"
        )
        create_tooltip(card3_frame, "📈 Rentabilité Lot\nPourcentage de profit sur investissement\nPlus c'est élevé, plus c'est rentable")
        
        card4_frame, self.kpi_cout = _create_modern_kpi_card(
            self.kpi_container, "Coût total lot", "#9b59b6", "white", "💎"
        )
        create_tooltip(card4_frame, "💎 Coût Total Lot\nInvestissement total nécessaire\npour acheter le lot optimal")

        # Contenu principal
        main = ttk.PanedWindow(self.master, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        details_frame = ttk.Frame(main)
        main.add(details_frame, weight=3)
        simulations_frame = ttk.Frame(main)
        main.add(simulations_frame, weight=1)

        ttk.Label(simulations_frame, text="Simulations sauvegardées", font=("Arial", 12, "bold")).pack(pady=6)
        
        # Boutons de gestion des simulations
        sim_buttons = ttk.Frame(simulations_frame)
        sim_buttons.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(sim_buttons, text="⭐ Favoris", command=self._toggle_favorite, style="warning.TButton", width=12).pack(side=tk.LEFT, padx=2)
        ttk.Button(sim_buttons, text="🗑️ Suppr", command=self._delete_simulation, style="danger.TButton", width=10).pack(side=tk.LEFT, padx=2)
        
        self.sim_listbox = tk.Listbox(simulations_frame, height=30, borderwidth=0, highlightthickness=0)
        self.sim_listbox.pack(fill=tk.BOTH, expand=True)
        self.sim_listbox.bind("<<ListboxSelect>>", self._on_sim_select)
        self.sim_listbox.bind("<Delete>", lambda e: self._delete_simulation())

        rpan = ttk.PanedWindow(details_frame, orient=tk.VERTICAL)
        rpan.pack(fill=tk.BOTH, expand=True)
        craft_frame = ttk.LabelFrame(rpan, text="💎 Prix & Ressources (F9)", padding=(10, 6), bootstyle="primary")
        data_frame = ttk.LabelFrame(rpan, text="🎯 Simulation & Calcul", padding=(10, 6), bootstyle="secondary")
        rpan.add(craft_frame, weight=2)
        rpan.add(data_frame, weight=3)

        top = ttk.Frame(craft_frame)
        top.pack(fill=tk.X, expand=True)
        top.columnconfigure(0, weight=1)
        self.craft_cost_label = ttk.Label(top, text="Coût Total : 0 K", font=("Arial", 11, "bold"))
        self.craft_cost_label.grid(row=0, column=0, sticky="w")
        # Frame pour la liste et les boutons
        list_frame = ttk.Frame(craft_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=6)
        
        self.price_listbox = tk.Listbox(list_frame, height=6, borderwidth=0, highlightthickness=0)
        self.price_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.price_listbox.bind("<Double-1>", self._edit_price)

        # Boutons de gestion des prix
        btn_frame = ttk.Frame(list_frame)
        btn_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        
        ttk.Button(btn_frame, text="➕", command=self._add_manual_price, 
                  style="success.TButton", width=3).pack(pady=(0, 2))
        ttk.Button(btn_frame, text="🗑️", command=self._delete_selected_price, 
                  style="danger.TButton", width=3).pack()
        
        # Calculateur simplifié
        calc_frame = ttk.Frame(craft_frame)
        calc_frame.pack(fill=tk.X, pady=(8, 0))
        
        ttk.Label(calc_frame, text="Items à craft:", font=("Arial", 10)).pack(side=tk.LEFT)
        self.qty_items_entry = ttk.Entry(calc_frame, width=8, font=("Arial", 10))
        self.qty_items_entry.pack(side=tk.LEFT, padx=(5, 10))
        self.qty_items_entry.insert(0, "1")
        self.qty_items_entry.bind("<Return>", lambda e: self._show_quick_lot_calc())
        
        ttk.Button(calc_frame, text="⚡ Calcul Rapide", command=self._show_quick_lot_calc, 
                  style="info.TButton", width=15).pack(side=tk.LEFT, padx=2)
        
# Zone de résultats supprimée - remplacée par le popup "Voir Lots"

        # Section item simplifié
        item_frame = ttk.Frame(data_frame)
        item_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(item_frame, text="Item:", font=("Arial", 10)).pack(side=tk.LEFT)
        self.item_name_entry = ttk.Entry(item_frame, width=20)
        self.item_name_entry.pack(side=tk.LEFT, padx=(5, 10))
        
        ttk.Button(item_frame, text="F8 Scanner", command=self._prepare_name_scan, style="secondary.TButton", width=10).pack(side=tk.LEFT, padx=(0, 10))
        
        self.metier_combo = ttk.Combobox(item_frame, values=["Coordonnier", "Bijoutier", "Forgeron", "Sculpteur", "Autre"], width=12)
        self.metier_combo.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(item_frame, text="💾 Sauver", command=self.save_simulation, style="success.TButton", width=8).pack(side=tk.RIGHT)
        


        # Section simulation principale
        sim_frame = ttk.LabelFrame(data_frame, text="🎯 Simulation Brisage", padding=(10, 8), bootstyle="info")
        sim_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Ligne 1: Valeur et coefficient
        row1 = ttk.Frame(sim_frame)
        row1.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(row1, text="Valeur test (K):").pack(side=tk.LEFT)
        self.valeur_brisage_initial_entry = ttk.Entry(row1, width=10)
        self.valeur_brisage_initial_entry.pack(side=tk.LEFT, padx=(5, 15))
        
        ttk.Label(row1, text="Coeff. (%):").pack(side=tk.LEFT)
        self.brisage_entry = ttk.Entry(row1, width=8)
        self.brisage_entry.pack(side=tk.LEFT, padx=(5, 15))
        
        ttk.Label(row1, text="Seuil (K):").pack(side=tk.LEFT)
        self.seuil_entry = ttk.Entry(row1, width=8)
        self.seuil_entry.pack(side=tk.LEFT, padx=(5, 15))
        self.seuil_entry.insert(0, "0")

        # Ligne 2: Rune focus et bouton
        row2 = ttk.Frame(sim_frame)
        row2.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(row2, text="Rune focus:").pack(side=tk.LEFT)
        self.rune_focus_entry = ttk.Entry(row2, width=15)
        self.rune_focus_entry.pack(side=tk.LEFT, padx=(5, 15))
        
        ttk.Button(row2, text="🚀 Calculer Profit", command=self.calculate_profit, style="info.TButton", width=15).pack(side=tk.RIGHT)
        
        # --- Section des résultats réels pour l'apprentissage automatique ---
        results_frame = ttk.LabelFrame(data_frame, text="🤖 Résultats Réels (Apprentissage IA)", padding=(10,5), bootstyle="warning")
        results_frame.pack(fill=tk.X, pady=5)
        results_frame.columnconfigure(1, weight=1)
        results_frame.columnconfigure(3, weight=1)
        
        ttk.Label(results_frame, text="📈 Taux final réel (%):").grid(row=0, column=0, sticky="w", pady=2)
        self.taux_reel_final_entry = ttk.Entry(results_frame, width=12)
        self.taux_reel_final_entry.grid(row=0, column=1, sticky="w", padx=6)
        
        ttk.Label(results_frame, text="🔢 Nb objets finaux:").grid(row=0, column=2, sticky="w", pady=2, padx=(20,0))
        self.nb_objets_finaux_entry = ttk.Entry(results_frame, width=12)
        self.nb_objets_finaux_entry.grid(row=0, column=3, sticky="w", padx=6)
        
        ttk.Button(results_frame, text="🧠 Enregistrer Test IA", command=self._save_learning_data, style="warning.TButton").grid(row=0, column=4, padx=8)
        
        # Section résultats compacte en 2 colonnes
        results_container = ttk.Frame(data_frame)
        results_container.pack(fill=tk.X, pady=8)
        
        # Titre section
        title_label = tk.Label(results_container, text="📊 Analyse Détaillée", 
                              font=("Arial", 11, "bold"), fg="#2c3e50")
        title_label.pack(anchor="w", pady=(0, 8))
        
        # Container 2 colonnes
        cols_frame = tk.Frame(results_container)
        cols_frame.pack(fill=tk.X)
        
        # Colonne gauche
        left_col = tk.Frame(cols_frame)
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Colonne droite  
        right_col = tk.Frame(cols_frame)
        right_col.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # Fonction pour créer des cartes compactes
        def _create_compact_card(parent, label, icon, color):
            card = tk.Frame(parent, bg=color, padx=10, pady=6)
            card.pack(fill=tk.X, pady=2)
            
            # Icône et texte sur la même ligne
            content = tk.Frame(card, bg=color)
            content.pack(fill=tk.X)
            
            icon_lbl = tk.Label(content, text=icon, font=("Arial", 10), fg="white", bg=color)
            icon_lbl.pack(side=tk.LEFT)
            
            text_lbl = tk.Label(content, text=label, font=("Arial", 9, "bold"), 
                               fg="white", bg=color, anchor="w")
            text_lbl.pack(side=tk.LEFT, padx=(6, 0), fill=tk.X, expand=True)
            
            return text_lbl
        
        # Répartition : Gauche = item test, Droite = gain runes
        self.profit_label = _create_compact_card(left_col, "Bénéfice (item test) :", "🎯", "#34495e")
        self.renta_label = _create_compact_card(left_col, "Rentabilité (item test) :", "📈", "#16a085") 
        self.gain_total_runes_label = _create_compact_card(right_col, "Gain Total des Runes :", "💎", "#8e44ad")
        
        # Labels cachés pour compatibilité
        self.lot_optimal_label = tk.Label(results_container, text="")
        self.cout_total_lot_label = tk.Label(results_container, text="")
        self.benefice_lot_label = tk.Label(results_container, text="")
        
        menubar = tk.Menu(self.master)
        file_menu = tk.Menu(menubar, tearoff=0)
        view_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Quitter", command=self._on_close)
        view_menu.add_checkbutton(label="Afficher somme flottante", variable=self.show_sum_popup_var, command=self._toggle_sum_popup)
        menubar.add_cascade(label="Fichier", menu=file_menu)
        menubar.add_cascade(label="Affichage", menu=view_menu)
        self.master.config(menu=menubar)

        # Barre d'état moderne
        status = ttk.Frame(self.master, padding=(10, 4))
        status.pack(fill=tk.X)
        ttk.Label(status, text="Raccourcis: F8 Scanner nom • F11 Lot optimal • Suppr pour effacer une simulation",
                  style="Subheader.TLabel").pack(anchor="w")

    def show_log(self):
        """Affiche la fenêtre de log des calculs."""
        if not self.log_window or not self.log_window.winfo_exists():
            self.log_window = LogWindow(self.master, self.log_text)
        else:
            self.log_window.lift()
            self.log_window.focus_force()
    
    def _capture_log(self, message):
        """Capture les logs pour affichage et sauvegarde."""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        log_entry = f"[{timestamp}] {message}"
        
        # Ajouter au log en mémoire
        self.log_text += log_entry + "\n"
        
        # Sauvegarder dans le fichier
        try:
            log_path = os.path.join(_get_app_dir(), "forgemagie_logs.txt")
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(log_entry + "\n")
        except Exception:
            pass  # Ignorer les erreurs de fichier
        
        # Mettre à jour la fenêtre de log si elle est ouverte
        if self.log_window and self.log_window.winfo_exists():
            self.log_window._refresh_log()

    def _toggle_sum_popup(self):
        if self.show_sum_popup_var.get():
            if not self.sum_popup or not self.sum_popup.winfo_exists():
                self.sum_popup = DraggableToplevel(self.master)
                self.sum_popup.overrideredirect(True)
                self.sum_popup.attributes("-topmost", True)
                self.sum_popup.attributes("-alpha", 0.85)
                
                # Force le popup à rester au premier plan
                self.sum_popup.lift()
                self.sum_popup.focus_force()
                
                self.sum_popup_label = ttk.Label(self.sum_popup, text="0 K", font=("Arial", 16, "bold"), padding=(10, 5), bootstyle="inverse-primary")
                self.sum_popup_label.pack(fill="both", expand=True)
                self.sum_popup_label.bind("<ButtonPress-1>", self.sum_popup._on_button_press)
                self.sum_popup_label.bind("<B1-Motion>", self.sum_popup._on_motion)
                self.sum_popup.minsize(width=150, height=50)
                
                # Démarrer le raffraîchissement automatique du topmost
                self._start_topmost_refresh()
                
            self.sum_popup.geometry(self.sum_popup_last_pos)
            # Force encore une fois au premier plan
            self.sum_popup.lift()
            self.sum_popup.attributes("-topmost", True)
        else:
            if self.sum_popup and self.sum_popup.winfo_exists():
                self.sum_popup.destroy(); self.sum_popup = None

    def _start_topmost_refresh(self):
        """Démarre le raffraîchissement automatique du topmost pour le popup."""
        def refresh_topmost():
            try:
                if self.sum_popup and self.sum_popup.winfo_exists() and self.show_sum_popup_var.get():
                    # Force le popup à rester au premier plan
                    self.sum_popup.lift()
                    self.sum_popup.attributes("-topmost", True)
                    # Programme le prochain raffraîchissement dans 1 seconde
                    self.master.after(1000, refresh_topmost)
            except Exception:
                pass  # Si le popup n'existe plus, on arrête silencieusement
        
        # Démarrer le raffraîchissement
        self.master.after(1000, refresh_topmost)

    def _force_popup_topmost(self):
        """Force le popup à passer au premier plan immédiatement."""
        try:
            if self.sum_popup and self.sum_popup.winfo_exists() and self.show_sum_popup_var.get():
                self.sum_popup.lift()
                self.sum_popup.attributes("-topmost", True)
                self.sum_popup.focus_force()
        except Exception:
            pass
    
    def _show_log_window(self):
        """Affiche la fenêtre de log des calculs."""
        if not self.log_window or not self.log_window.winfo_exists():
            self.log_window = LogWindow(self.master, self.log_text)
        else:
            self.log_window.lift()
            self.log_window.focus_force()
    
    def _capture_log(self, text):
        """Capture le texte du log et l'ajoute à l'historique + sauvegarde fichier."""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]  # Millisecondes
        log_entry = f"[{timestamp}] {text}\n"
        self.log_text += log_entry
        
        # Sauvegarde automatique dans un fichier
        try:
            log_path = os.path.join(_get_app_dir(), "forgemagie_logs.txt")
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(log_entry)
                f.flush()  # Forcer l'écriture immédiate
        except Exception as e:
            print(f"Erreur sauvegarde log Forgemagie: {e}")
        
        # Limiter la taille du log (garder les 1000 dernières lignes)
        lines = self.log_text.split('\n')
        if len(lines) > 1000:
            self.log_text = '\n'.join(lines[-1000:])
        
        # Mettre à jour la fenêtre de log si elle est ouverte
        if self.log_window and self.log_window.winfo_exists():
            self.log_window.text_widget.insert(tk.END, log_entry)
            self.log_window.text_widget.see(tk.END)

    def _update_sum_popup_text(self):
        if self.sum_popup and self.sum_popup.winfo_exists():
            # Ligne du total (existante)
            total_text = f"{self.current_craft_cost:,.0f} K".replace(",", " ")
            self.sum_popup_label.config(text=total_text)
            self.sum_popup.update_idletasks()
            self.sum_popup.geometry(f"+{self.sum_popup.winfo_x()}+{self.sum_popup.winfo_y()}")
            
            # Force encore le topmost à chaque mise à jour
            self.sum_popup.lift()
            self.sum_popup.attributes("-topmost", True)
    
    def _update_blue_popup_with_last_price(self, last_price, last_quantity=None):
        """Met à jour la fenêtre bleue avec le dernier prix OCR."""
        try:
            if not hasattr(self, 'last_ocr_price_label'):
                # Créer les labels si ils n'existent pas
                if self.sum_popup and self.sum_popup.winfo_exists():
                    # Label dernier prix
                    self.last_ocr_price_label = tk.Label(self.sum_popup,
                                                        text=f"✅ {last_price:,} K".replace(",", " "),
                                                        font=("Arial", 10, "bold"),
                                                        fg="white", bg="#3498db")
                    self.last_ocr_price_label.pack(side=tk.TOP, before=self.sum_popup_label)

                    # Label quantité du dernier lot détecté
                    qty_text = f"📦 {last_quantity} unités" if last_quantity else "📦 Pas de lot"
                    self.lots_count_label = tk.Label(self.sum_popup,
                                                    text=qty_text,
                                                    font=("Arial", 9),
                                                    fg="#ecf0f1", bg="#3498db")
                    self.lots_count_label.pack(side=tk.TOP, before=self.sum_popup_label)

                    # Redimensionner la fenêtre pour 3 lignes
                    self.sum_popup.update_idletasks()
                    current_width = self.sum_popup.winfo_width()
                    self.sum_popup.geometry(f"{current_width}x80")
            else:
                # Mettre à jour les textes existants
                if self.sum_popup and self.sum_popup.winfo_exists():
                    self.last_ocr_price_label.config(text=f"✅ {last_price:,} K".replace(",", " "))

                    # Mettre à jour la quantité du dernier lot
                    qty_text = f"📦 {last_quantity} unités" if last_quantity else "📦 Pas de lot"
                    if hasattr(self, 'lots_count_label'):
                        self.lots_count_label.config(text=qty_text)

        except Exception as e:
            self._capture_log(f"❌ Erreur mise à jour fenêtre bleue: {e}")

    def _update_blue_popup_with_lot_calc(self, nb_items, all_resources):
        """Met à jour le popup bleu avec le calcul de lots."""
        try:
            if not self.sum_popup or not self.sum_popup.winfo_exists():
                return
                
            # Supprimer tous les labels existants SAUF le total (self.sum_popup_label)
            for widget in self.sum_popup.winfo_children():
                if widget != self.sum_popup_label:
                    widget.destroy()
            
            # Réinitialiser les références
            if hasattr(self, 'last_ocr_price_label'):
                delattr(self, 'last_ocr_price_label')
            if hasattr(self, 'lots_count_label'):
                delattr(self, 'lots_count_label')
            
            # Titre avec nombre d'items
            title_label = tk.Label(self.sum_popup,
                                 text=f"📦 {nb_items} item(s)",
                                 font=("Arial", 10, "bold"),
                                 fg="white", bg="#3498db")
            title_label.pack(side=tk.TOP, before=self.sum_popup_label)
            
            # Frame pour contenir tous les lots sur UNE SEULE ligne
            lots_frame = tk.Frame(self.sum_popup, bg="#3498db")
            lots_frame.pack(side=tk.TOP, before=self.sum_popup_label, pady=2)
            
            # Créer les lots colorés horizontalement sur une seule ligne
            lot_colors = ["#e74c3c", "#f39c12", "#f1c40f", "#27ae60", "#9b59b6", "#e67e22", "#95a5a6"]
            
            for i, (name, qty) in enumerate(all_resources.items()):
                color = lot_colors[i % len(lot_colors)]
                lot_label = tk.Label(lots_frame,
                                   text=f"{qty}x{name}",  # Plus compact : pas d'espace
                                   font=("Arial", 8, "bold"),
                                   fg="white", bg=color,
                                   padx=3, pady=1)  # Padding réduit pour plus compact
                lot_label.pack(side=tk.LEFT, padx=1)
            
            # Redimensionner le popup de manière adaptative
            self.sum_popup.update_idletasks()
            
            # Calculer la taille nécessaire automatiquement
            required_width = self.sum_popup.winfo_reqwidth()
            required_height = self.sum_popup.winfo_reqheight()
            
            # Ajouter une marge de sécurité
            final_width = max(200, required_width + 20)  # Minimum 200px + marge
            final_height = max(70, required_height + 10)  # Minimum 70px + marge
            
            # S'assurer que la fenêtre n'est pas trop large (limiter à 600px)
            final_width = min(final_width, 600)
            
            self.sum_popup.geometry(f"{final_width}x{final_height}")
            
            self._capture_log(f"📐 Popup redimensionné: {final_width}x{final_height} (requis: {required_width}x{required_height})")
            
        except Exception as e:
            self._capture_log(f"❌ Erreur calcul lots dans popup bleu: {e}")

    def _setup_hotkeys(self):
        try:
            keyboard.add_hotkey(config.ADD_PRICE_KEY, lambda: self.master.after(0, self.add_price), suppress=True)
            keyboard.add_hotkey(config.SCAN_NAME_KEY, lambda: self.master.after(0, self.scan_item_name), suppress=True)
            
            keyboard.add_hotkey('f11', self._prepare_and_lancer_calculateur)
            
            keyboard.wait(config.EXIT_KEY)
        except Exception as e:
            try: self.master.after(0, lambda: messagebox.showwarning("Hotkeys", f"Impossible d'init. les hotkeys : {e}", parent=self.master))
            except Exception: pass

    def _prepare_and_lancer_calculateur(self):
        """Récupère les données de l'interface et lance le calculateur avec formule maîtresse."""
        try:
            importlib.reload(brisage_calculator)
            
            params = {
                'item_name': self.item_name_entry.get().strip() or "Item sans nom",
                'cout_craft': self.current_craft_cost,
                'valeur_depart_test': int(self.valeur_brisage_initial_entry.get().replace(" ", "")),
                'coeff_depart_test': float(self.brisage_entry.get().replace(" ", "").replace(",", ".")),
                'seuil': int(self.seuil_entry.get().replace(" ", ""))
            }

            if params['cout_craft'] <= 0:
                messagebox.showwarning("Données manquantes", "Le coût du craft est à 0. Utilise F9 pour ajouter des prix.", parent=self.master)
                return

            # Capturer le log en redirigeant stdout
            import io
            import sys
            
            # Sauvegarder stdout original
            old_stdout = sys.stdout
            # Créer un buffer pour capturer la sortie
            output_buffer = io.StringIO()
            sys.stdout = output_buffer
            
            try:
                resultats = brisage_calculator.calculer_lot_optimal(params)
            finally:
                # Restaurer stdout et récupérer la sortie
                sys.stdout = old_stdout
                captured_output = output_buffer.getvalue()
                output_buffer.close()
                
                # Capturer le log
                self._capture_log(f"🚀 Lancement du calculateur avec F11")
                self._capture_log(f"📋 Paramètres : {params}")
                self._capture_log(captured_output)
            
            self._capture_log(f"🔍 Debug resultats: {resultats}")
            
            if resultats:
                lot_optimal = resultats['nombre_optimal']
                profit_total = resultats['profit_total']
                cout_total_lot = resultats['cout_total_lot']
                gain_total_runes = resultats['gain_total_runes']
                renta_lot = (profit_total / cout_total_lot * 100) if cout_total_lot > 0 else 0.0
                
                self._capture_log(f"📊 Valeurs pour KPI: lot={lot_optimal}, profit={profit_total}, renta={renta_lot:.1f}%, cout={cout_total_lot}")
                
                profit_color = self.master.style.colors.success if profit_total >= 0 else self.master.style.colors.danger
                
                self.lot_optimal_label.config(text=f"Lot Optimal (F11) : {lot_optimal} item(s)", foreground=profit_color)
                self.cout_total_lot_label.config(text=f"Coût Total du Lot : {int(cout_total_lot):,} K".replace(",", " "), foreground="blue")
                self.benefice_lot_label.config(text=f"Bénéfice du Lot : {int(profit_total):,.0f} K".replace(",", " "), foreground=profit_color)
                self.gain_total_runes_label.config(text=f"Gain Total des Runes : {int(gain_total_runes):,.0f} K".replace(",", " "), foreground=self.master.style.colors.success)
                
                self.profit_label.config(text="Bénéfice (1 item) :")
                self.renta_label.config(text="Rentabilité (1 item) :")
                
                # Mettre à jour le popup bleu avec le coût total du lot
                self._update_sum_popup_text()

                # Mettre à jour les KPI modernes
                try:
                    self._capture_log(f"🔧 Mise à jour KPI: lot={lot_optimal}, profit={profit_total}, renta={renta_lot:.1f}%, cout={cout_total_lot}")
                    
                    self.kpi_lot.config(text=f"{lot_optimal}")
                    self._capture_log(f"✅ KPI lot optimal mis à jour: {lot_optimal}")
                    
                    profit_text = f"{int(profit_total):,} K".replace(",", " ")
                    self.kpi_profit.config(text=profit_text)
                    self._capture_log(f"✅ KPI profit mis à jour: {profit_text}")
                    
                    renta_text = f"{renta_lot:.1f} %"
                    self.kpi_renta.config(text=renta_text)
                    self._capture_log(f"✅ KPI rentabilité mis à jour: {renta_text}")
                    
                    cout_text = f"{int(cout_total_lot):,} K".replace(",", " ")
                    self.kpi_cout.config(text=cout_text)
                    self._capture_log(f"✅ KPI coût mis à jour: {cout_text}")
                    
                except Exception as e:
                    self._capture_log(f"❌ Erreur mise à jour KPI: {e}")
                    import traceback
                    self._capture_log(f"📊 Stacktrace: {traceback.format_exc()}")

        except ValueError:
            messagebox.showerror("Erreur de Saisie", "Vérifiez que tous les champs de calcul sont des nombres valides.", parent=self.master)
        except Exception as e:
            messagebox.showerror("Erreur Inattendue", f"Une erreur est survenue : {e}", parent=self.master)


    def add_price(self):
        """OCR simplifié et fiable pour détecter les prix."""
        PRICE_CAPTURE_WIDTH, PRICE_CAPTURE_HEIGHT = 360, 47
        PRICE_OFFSET_X, PRICE_OFFSET_Y = 31, 70
        IMAGE_ZOOM, IMAGE_CONTRAST, CAPTURE_DELAY = 2.5, 2.2, 0.25
        try:
            time.sleep(CAPTURE_DELAY)
            mx, my = pyautogui.position()
            
            # Capture principale (méthode qui marchait)
            left, top = mx + PRICE_OFFSET_X, my + PRICE_OFFSET_Y
            ss = pyautogui.screenshot(region=(left, top, PRICE_CAPTURE_WIDTH, PRICE_CAPTURE_HEIGHT))
            
            # Preprocessing simple mais efficace
            img = ss.resize((int(ss.width * IMAGE_ZOOM), int(ss.height * IMAGE_ZOOM)), Image.LANCZOS)
            img = img.convert("L")
            img = ImageOps.invert(img)
            img = ImageEnhance.Contrast(img).enhance(IMAGE_CONTRAST)
            
            # OCR optimisé basé sur les tests OCR Helper
            price = None
            # Configuration optimale : OpenCV + Tesseract avec contraste élevé
            configs = [r"--oem 1 --psm 6", r"--oem 3 --psm 6", r"--oem 3 --psm 7", r"--oem 3 --psm 8"]

            for config in configs:
                try:
                    text = pytesseract.image_to_string(img, lang="fra", config=config)
                    price, detected_quantity = self._find_price_from_text(text)
                    if price and price > 0:
                        self._capture_log(f"🔍 OCR : {price:,} K détecté (config: {config})")
                        break
                except Exception:
                    continue
            
            clean = re.sub(r"[^\d]", "", str(price)) if price is not None else ""

            # Si aucun prix n'a été détecté automatiquement, utiliser le popup de correction
            if price is None or price <= 0:
                OCRCorrectionPopup(self.master, clean, lambda p: self._add_corrected_price(p, []))
            else:
                # Prix détecté automatiquement, l'ajouter directement
                self.current_prices.append(price)
                
                self._recalculate_and_refresh()
                self._capture_log(f"✅ Prix auto-ajouté: {price:,} K")
                
                # Mettre à jour la fenêtre bleue avec le dernier prix et la quantité détectée
                self._update_blue_popup_with_last_price(price, detected_quantity)
            
        except Exception as exc:
            messagebox.showerror("Erreur Capture", f"Erreur pendant la capture/OCR :\n{exc}", parent=self.master)

    def scan_item_name(self):
        PRICE_OFFSET_X, PRICE_OFFSET_Y = 31, 70
        ITEM_NAME_CAPTURE_WIDTH, ITEM_NAME_CAPTURE_HEIGHT = 300, 50
        ITEM_NAME_OFFSET_Y_RELATIVE = -85
        IMAGE_ZOOM, IMAGE_CONTRAST, CAPTURE_DELAY = 2, 2.2, 0.25
        try:
            time.sleep(CAPTURE_DELAY)
            mx, my = pyautogui.position()
            top = (my + PRICE_OFFSET_Y) + ITEM_NAME_OFFSET_Y_RELATIVE
            left = mx + PRICE_OFFSET_X
            ss = pyautogui.screenshot(region=(left, top, ITEM_NAME_CAPTURE_WIDTH, ITEM_NAME_CAPTURE_HEIGHT))
            img = ss.resize((int(ss.width * IMAGE_ZOOM), int(ss.height * IMAGE_ZOOM)), Image.LANCZOS)
            img = img.convert("L"); img = ImageOps.invert(img)
            img = ImageEnhance.Contrast(img).enhance(IMAGE_CONTRAST)
            text = pytesseract.image_to_string(img, lang="fra", config=r"--oem 3 --psm 6")
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            name = lines[0] if lines else "Scan échoué"
            self.item_name_entry.delete(0, tk.END)
            self.item_name_entry.insert(0, name)
            messagebox.showinfo("Scan terminé", f"Nom détecté : {name}", parent=self.master)
        except Exception as exc:
            messagebox.showerror("Erreur Scan", f"Erreur durant le scan du nom :\n{exc}", parent=self.master)

    def _prepare_name_scan(self):
        messagebox.showinfo("Scan du nom", "Survole l'item dans Dofus et appuie sur F8.", parent=self.master)


    
    def _auto_register_resource_quantity(self, quantity, ocr_text):
        """Enregistre automatiquement la quantité de ressource détectée dans un lot."""
        try:
            # Créer un nom de lot automatique simple
            if not hasattr(self, 'resource_quantities'):
                self.resource_quantities = []
            
            # IMPORTANT: Lier le lot à l'index du prix qui va être ajouté
            price_index = len(self.current_prices)  # Le prix va être ajouté juste après
            
            # Générer le nom basé sur l'index du prix, pas sur la longueur des lots
            resource_name = f"{chr(65 + price_index)}"  # A, B, C...
            
            # S'assurer que la liste resource_quantities a la bonne taille
            while len(self.resource_quantities) <= price_index:
                self.resource_quantities.append(None)  # Remplir les trous
            
            # Enregistrer à l'index correspondant au prix
            self.resource_quantities[price_index] = {
                "quantity": quantity,
                "resource": resource_name,
                "source": "F9_auto"
            }
            
            self._capture_log(f"📦 Ressource auto-détectée: {quantity}x {resource_name} (index {price_index})")
                
        except Exception as e:
            self._capture_log(f"⚠️ Erreur enregistrement ressource: {e}")
    
    def _check_missing_lot_after_price_added(self):
        """Vérifie si le dernier prix ajouté a un lot correspondant, sinon propose d'en ajouter un."""
        try:
            # Index du dernier prix ajouté
            last_price_index = len(self.current_prices) - 1
            
            # Si aucun prix n'a été ajouté, sortir
            if last_price_index < 0:
                return
            
            # Vérifier si ce prix a un lot correspondant
            has_lot = False
            if hasattr(self, 'resource_quantities') and self.resource_quantities:
                if last_price_index < len(self.resource_quantities) and self.resource_quantities[last_price_index] is not None:
                    has_lot = True
            
            if not has_lot:
                # Aucun lot détecté pour ce prix, proposer d'en ajouter un
                if last_price_index < len(self.current_prices):
                    last_price = self.current_prices[last_price_index]
                    price_value = last_price["price"] if isinstance(last_price, dict) else last_price
                    
                    self._capture_log(f"⚠️ Lot manquant pour le prix {price_value:,} K")
                    self._show_missing_lot_popup(last_price_index, price_value)
                
        except Exception as e:
            self._capture_log(f"❌ Erreur vérification lot: {e}")
    
    def _show_missing_lot_popup(self, price_index, price_value):
        """Affiche un popup pour ajouter manuellement un lot manquant."""
        popup = tk.Toplevel(self.master)
        popup.title("Lot Manquant")
        popup.geometry("400x250")
        popup.transient(self.master)
        popup.grab_set()
        
        # Centrer le popup
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
        
        main_frame = ttk.Frame(popup, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Titre
        ttk.Label(main_frame, text="🔍 Lot Manquant Détecté", font=("Arial", 12, "bold")).pack(pady=(0, 10))
        
        # Message d'information
        info_text = f"Prix détecté : {price_value:,} K\n\nAucun lot n'a été détecté automatiquement.\nVoulez-vous ajouter les informations du lot ?".replace(",", " ")
        ttk.Label(main_frame, text=info_text, font=("Arial", 10), justify=tk.CENTER).pack(pady=(0, 15))
        
        # Champ quantité
        ttk.Label(main_frame, text="Quantité du lot:", font=("Arial", 10)).pack(anchor="w")
        qty_var = tk.StringVar()
        qty_entry = ttk.Entry(main_frame, textvariable=qty_var, width=15, font=("Arial", 11))
        qty_entry.pack(pady=(5, 15), fill=tk.X)
        
        # Boutons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(15, 0))
        
        def add_manual_lot():
            try:
                qty = int(qty_var.get())
                if qty <= 0:
                    messagebox.showerror("Erreur", "La quantité doit être positive.", parent=popup)
                    return
                
                # Créer le lot manuellement
                if not hasattr(self, 'resource_quantities'):
                    self.resource_quantities = []
                
                # S'assurer que la liste a la bonne taille
                while len(self.resource_quantities) <= price_index:
                    self.resource_quantities.append(None)
                
                # Générer le nom du lot
                resource_name = f"{chr(65 + price_index)}"
                
                # Ajouter le lot à l'index correct
                self.resource_quantities[price_index] = {
                    "quantity": qty,
                    "resource": resource_name,
                    "source": "Manuel"
                }
                
                self._capture_log(f"➕ Lot manuel ajouté: {qty}x {resource_name} (index {price_index})")
                self._recalculate_and_refresh()
                popup.destroy()
                
            except ValueError:
                messagebox.showerror("Erreur", "La quantité doit être un nombre.", parent=popup)
        
        def skip_lot():
            self._capture_log(f"⏭️ Lot ignoré pour le prix {price_value:,} K")
            popup.destroy()
        
        # Disposition des boutons
        ttk.Button(btn_frame, text="✅ Ajouter Lot", command=add_manual_lot, style="success.TButton").pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text="⏭️ Ignorer", command=skip_lot, style="secondary.TButton").pack(side=tk.RIGHT, padx=(5, 5))
        
        # Focus sur le champ quantité
        qty_entry.focus_set()
    

    


    def _simple_quantity_detection(self, mx, my):
        """Détection simplifiée des quantités de ressources."""
        try:
            # Zone réduite et plus ciblée
            left, top = mx - 50, my - 150
            ss = pyautogui.screenshot(region=(left, top, 300, 200))
            
            # Preprocessing minimal
            img = ss.resize((int(ss.width * 1.2), int(ss.height * 1.2)), Image.LANCZOS)
            img = img.convert("L")
            img = ImageEnhance.Contrast(img).enhance(1.5)
            
            # OCR simple
            text = pytesseract.image_to_string(img, lang="fra", config=r"--oem 3 --psm 6")
            
            # Parser basique : chercher juste les chiffres suivis de mots
            resources = []
            lines = text.split('\n')
            for line in lines:
                line = line.strip()
                if len(line) < 3:
                    continue
                    
                # Patterns améliorés pour les quantités
                patterns = [
                    r'^(\d{1,3})\s+([A-Za-zÀ-ÿ\s]{3,})',  # "35 Ressource Name"
                    r'(\d{1,3})x\s*([A-Za-zÀ-ÿ\s]{3,})',  # "35x Ressource"
                    r'(\d{1,3})\s*x\s*([A-Za-zÀ-ÿ\s]{3,})',  # "35 x Ressource"
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, line, re.IGNORECASE)
                    if match:
                        quantity = int(match.group(1))
                        resource_name = match.group(2).strip()
                        
                        # Filtrer les faux positifs évidents
                        if (1 <= quantity <= 999 and 
                            len(resource_name) >= 3 and 
                            not any(word in resource_name.lower() for word in ['prix', 'lot', 'poid', 'kg', 'kama', 'poids'])):
                            
                            resources.append({
                                "name": resource_name,
                                "quantity": quantity
                            })
                            
                            self._capture_log(f"📦 Quantité détectée: {quantity}x {resource_name}")
                            
                            # Limite à 5 ressources pour éviter le spam
                            if len(resources) >= 5:
                                break
                        break  # Pattern trouvé, passer à la ligne suivante
            
            if resources:
                self._capture_log(f"📦 {len(resources)} ressource(s) détectée(s)")
            
            return resources
            
        except Exception:
            return []

    def _add_corrected_price(self, price: int, quantity_data=None):
        if price and price > 0:
            # Ajouter le prix avec les données de quantité
            price_entry = {
                "price": price,
                "quantity_data": quantity_data or []
            }
            self.current_prices.append(price_entry)
            self._recalculate_and_refresh()
            # Force le popup au premier plan après ajout d'un prix
            self._force_popup_topmost()

    def _edit_price(self, event=None):
        sel = self.price_listbox.curselection()
        if not sel: return
        idx = sel[0]
        cur_entry = self.current_prices[idx]
        cur_price = cur_entry["price"] if isinstance(cur_entry, dict) else cur_entry
        # Créer un popup pour modifier/supprimer prix ET quantité du lot
        popup = tk.Toplevel(self.master)
        popup.title("Modifier Prix et Lot")
        popup.geometry("450x350")
        popup.transient(self.master)
        popup.grab_set()
        
        # Centrer le popup
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
        
        main_frame = ttk.Frame(popup, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Titre
        ttk.Label(main_frame, text=f"Prix #{idx + 1}", font=("Arial", 12, "bold")).pack(pady=(0, 15))
        
        # Prix
        ttk.Label(main_frame, text="Prix (K):", font=("Arial", 10)).pack(anchor="w")
        price_var = tk.StringVar(value=str(cur_price))
        price_entry = ttk.Entry(main_frame, textvariable=price_var, width=15)
        price_entry.pack(pady=(5, 15), fill=tk.X)
        price_entry.focus_set()  # Focus par défaut sur le prix
        
        # Quantité du lot (toujours disponible maintenant)
        qty_var = tk.StringVar()
        existing_lot = None
        
        # Debug info
        self._capture_log(f"🔧 Debug: idx={idx}, resource_quantities length={len(self.resource_quantities) if hasattr(self, 'resource_quantities') else 'None'}")
        
        # Vérifier s'il y a un lot existant
        if hasattr(self, 'resource_quantities') and self.resource_quantities and idx < len(self.resource_quantities):
            existing_lot = self.resource_quantities[idx]
            if existing_lot is not None:  # Lot existant
                ttk.Label(main_frame, text=f"Quantité {existing_lot['resource']}:", font=("Arial", 10)).pack(anchor="w")
                qty_var.set(str(existing_lot['quantity']))
                self._capture_log(f"🔧 Debug: Lot trouvé - {existing_lot['resource']}: {existing_lot['quantity']} unités")
            else:
                # Pas de lot mais index existe
                lot_letter = chr(65 + idx)  # A, B, C...
                ttk.Label(main_frame, text=f"Ajouter lot {lot_letter} (optionnel):", font=("Arial", 10)).pack(anchor="w")
        else:
            # Pas de liste ou index inexistant
            lot_letter = chr(65 + idx)  # A, B, C...
            ttk.Label(main_frame, text=f"Ajouter lot {lot_letter} (optionnel):", font=("Arial", 10)).pack(anchor="w")
        
        # Champ de quantité (toujours disponible)
        qty_entry = ttk.Entry(main_frame, textvariable=qty_var, width=15)
        qty_entry.pack(pady=(5, 5), fill=tk.X)
        
        # Aide
        help_label = ttk.Label(main_frame, text="Laissez vide si pas de lot associé", 
                              font=("Arial", 8), foreground="gray")
        help_label.pack(anchor="w", pady=(0, 15))
        
        # Espace pour les boutons
        button_spacer = ttk.Frame(main_frame, height=20)
        button_spacer.pack()
        
        # Boutons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        def save_changes():
            try:
                new_price = int(price_var.get())
                if new_price <= 0:
                    messagebox.showerror("Erreur", "Le prix doit être positif.", parent=popup)
                    return
                
                # Sauvegarder le prix
                if isinstance(cur_entry, dict):
                    cur_entry["price"] = new_price
                else:
                    self.current_prices[idx] = new_price
                
                # Gestion du lot (création ou modification)
                qty_text = qty_var.get().strip()
                if qty_text:  # Si une quantité est saisie
                    try:
                        new_qty = int(qty_text)
                        if new_qty <= 0:
                            messagebox.showerror("Erreur", "La quantité doit être positive.", parent=popup)
                            return
                        
                        # Initialiser resource_quantities si nécessaire
                        if not hasattr(self, 'resource_quantities'):
                            self.resource_quantities = []
                        
                        # Étendre la liste si nécessaire
                        while len(self.resource_quantities) <= idx:
                            self.resource_quantities.append(None)
                        
                        # Créer ou modifier le lot
                        lot_letter = chr(65 + idx)  # A, B, C...
                        if self.resource_quantities[idx] is not None:
                            # Modifier lot existant
                            old_qty = self.resource_quantities[idx]['quantity']
                            self.resource_quantities[idx]['quantity'] = new_qty
                            self._capture_log(f"📝 Lot {self.resource_quantities[idx]['resource']} modifié: {old_qty} → {new_qty} unités")
                        else:
                            # Créer nouveau lot
                            self.resource_quantities[idx] = {
                                'resource': lot_letter,
                                'quantity': new_qty
                            }
                            self._capture_log(f"➕ Nouveau lot {lot_letter}: {new_qty} unités créé pour prix #{idx + 1}")
                        
                    except ValueError:
                        messagebox.showerror("Erreur", "La quantité doit être un nombre valide.", parent=popup)
                        return
                else:
                    # Quantité vide : supprimer le lot s'il existe
                    if (hasattr(self, 'resource_quantities') and 
                        self.resource_quantities and 
                        idx < len(self.resource_quantities) and 
                        self.resource_quantities[idx] is not None):
                        
                        lot_name = self.resource_quantities[idx]['resource']
                        self.resource_quantities[idx] = None
                        self._capture_log(f"🗑️ Lot {lot_name} supprimé du prix #{idx + 1}")
                    
                    self._capture_log(f"📝 Prix modifié: {cur_price:,} K → {new_price:,} K (pas de lot)")
                
                self._recalculate_and_refresh()
                popup.destroy()
                
            except ValueError:
                messagebox.showerror("Erreur", "Le prix doit être un nombre.", parent=popup)
        
        def delete_price():
            result = messagebox.askyesno("Supprimer", 
                                       f"Supprimer ce prix de {cur_price:,} K ?\n\nCette action est irréversible.".replace(",", " "), 
                                       parent=popup)
            if result:
                # Supprimer le prix
                del self.current_prices[idx]
                
                # Supprimer le lot correspondant si il existe
                if hasattr(self, 'resource_quantities') and idx < len(self.resource_quantities):
                    lot_name = self.resource_quantities[idx]['resource']
                    del self.resource_quantities[idx]
                    self._capture_log(f"🗑️ Prix et {lot_name} supprimés")
                else:
                    self._capture_log(f"🗑️ Prix {cur_price:,} K supprimé".replace(",", " "))
                
                self._recalculate_and_refresh()
                popup.destroy()
        
        # Boutons avec espacement
        delete_btn = ttk.Button(btn_frame, text="🗑️ Supprimer", command=delete_price, style="danger.TButton", width=12)
        delete_btn.pack(side=tk.LEFT)
        
        cancel_btn = ttk.Button(btn_frame, text="❌ Annuler", command=popup.destroy, style="secondary.TButton", width=12)
        cancel_btn.pack(side=tk.RIGHT, padx=(5, 0))
        
        save_btn = ttk.Button(btn_frame, text="✅ Sauvegarder", command=save_changes, style="success.TButton", width=12)
        save_btn.pack(side=tk.RIGHT, padx=(5, 5))
        
        # Bindings Enter pour validation
        price_entry.bind("<Return>", lambda e: save_changes())
        qty_entry.bind("<Return>", lambda e: save_changes())
        popup.bind("<Return>", lambda e: save_changes())
        
        # Focus sur le champ prix
        price_entry.focus_set()
        price_entry.select_range(0, tk.END)
    
    def _add_manual_price(self):
        """Ajouter manuellement un prix à la liste."""
        popup = tk.Toplevel(self.master)
        popup.title("Ajouter Prix Manuel")
        popup.geometry("400x280")
        popup.transient(self.master)
        popup.grab_set()
        
        # Centrer le popup
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
        
        main_frame = ttk.Frame(popup, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Titre
        ttk.Label(main_frame, text="Nouveau Prix", font=("Arial", 12, "bold")).pack(pady=(0, 15))
        
        # Prix
        ttk.Label(main_frame, text="Prix (K):", font=("Arial", 10)).pack(anchor="w")
        price_var = tk.StringVar()
        price_entry = ttk.Entry(main_frame, textvariable=price_var, width=15)
        price_entry.pack(pady=(5, 10), fill=tk.X)
        
        # Quantité optionnelle
        ttk.Label(main_frame, text="Quantité (optionnel):", font=("Arial", 10)).pack(anchor="w")
        qty_var = tk.StringVar()
        qty_entry = ttk.Entry(main_frame, textvariable=qty_var, width=15)
        qty_entry.pack(pady=(5, 15), fill=tk.X)
        
        # Boutons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(15, 0))
        
        def save_manual_price():
            try:
                new_price = int(price_var.get())
                if new_price <= 0:
                    messagebox.showerror("Erreur", "Le prix doit être positif.", parent=popup)
                    return
                
                # Ajouter le prix à la liste
                self.current_prices.append(new_price)
                
                # Ajouter la quantité si spécifiée
                if qty_var.get().strip():
                    try:
                        qty = int(qty_var.get())
                        if qty > 0:
                            if not hasattr(self, 'resource_quantities'):
                                self.resource_quantities = []
                            
                            # Générer un nom de lot
                            lot_letter = chr(ord('A') + len(self.resource_quantities))
                            self.resource_quantities.append({
                                'resource': f'{lot_letter}',
                                'quantity': qty
                            })
                            self._capture_log(f"➕ Prix manuel {new_price:,} K + {lot_letter}: {qty} unités")
                        else:
                            self._capture_log(f"➕ Prix manuel {new_price:,} K ajouté")
                    except ValueError:
                        self._capture_log(f"➕ Prix manuel {new_price:,} K ajouté (quantité invalide ignorée)")
                else:
                    self._capture_log(f"➕ Prix manuel {new_price:,} K ajouté")
                
                self._recalculate_and_refresh()
                popup.destroy()
                
            except ValueError:
                messagebox.showerror("Erreur", "Le prix doit être un nombre.", parent=popup)
        
        # Disposition des boutons
        ttk.Button(btn_frame, text="✅ Ajouter", command=save_manual_price, style="success.TButton").pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text="❌ Annuler", command=popup.destroy, style="secondary.TButton").pack(side=tk.RIGHT)
        
        # Bindings Enter pour validation
        price_entry.bind("<Return>", lambda e: save_manual_price())
        qty_entry.bind("<Return>", lambda e: save_manual_price())
        popup.bind("<Return>", lambda e: save_manual_price())
        
        # Focus sur le champ prix
        price_entry.focus_set()

    def _delete_selected_price(self):
        """Supprimer le prix sélectionné de la liste."""
        sel = self.price_listbox.curselection()
        if not sel:
            messagebox.showwarning("Aucune sélection", "Veuillez sélectionner un prix à supprimer.", parent=self.master)
            return
        
        idx = sel[0]
        if idx >= len(self.current_prices):
            return
            
        cur_entry = self.current_prices[idx]
        cur_price = cur_entry["price"] if isinstance(cur_entry, dict) else cur_entry
        
        result = messagebox.askyesno("Supprimer Prix", 
                                   f"Supprimer ce prix de {cur_price:,} K ?\n\nCette action est irréversible.".replace(",", " "), 
                                   parent=self.master)
        if result:
            # Supprimer le prix
            del self.current_prices[idx]
            
            # Supprimer le lot correspondant si il existe
            if hasattr(self, 'resource_quantities') and idx < len(self.resource_quantities):
                lot_name = self.resource_quantities[idx]['resource']
                del self.resource_quantities[idx]
                self._capture_log(f"🗑️ Prix et {lot_name} supprimés")
            else:
                self._capture_log(f"🗑️ Prix {cur_price:,} K supprimé".replace(",", " "))
            
            self._recalculate_and_refresh()

    def _recalculate_and_refresh(self):
        # Calculer le coût en gérant les nouveaux et anciens formats
        total_cost = 0
        for entry in self.current_prices:
            if isinstance(entry, dict):
                total_cost += entry["price"]
            else:
                total_cost += entry
        
        self.current_craft_cost = total_cost
        self.craft_cost_label.config(text=f"Coût Total : {self.current_craft_cost:,.0f} K".replace(",", " "))
        self.price_listbox.delete(0, tk.END)
        
        # Afficher les prix avec leurs lots correspondants (par index)
        for i, entry in enumerate(self.current_prices):
            if isinstance(entry, dict):
                price = entry["price"]
                quantity_data = entry.get("quantity_data", [])
                
                # Chercher si ce prix (index i) a un lot auto-détecté correspondant
                lot_info = ""
                if hasattr(self, 'resource_quantities') and self.resource_quantities:
                    if i < len(self.resource_quantities) and self.resource_quantities[i] is not None:
                        lot = self.resource_quantities[i]
                        lot_info = f" → {lot['resource']}: {lot['quantity']} unités"
                
                if quantity_data:
                    resources_str = ", ".join([f"{r['quantity']}x {r['name']}" for r in quantity_data[:2]])
                    if len(quantity_data) > 2:
                        resources_str += "..."
                    display = f"  - {price:,.0f} K ({resources_str}){lot_info}".replace(",", " ")
                else:
                    display = f"  - {price:,.0f} K{lot_info}".replace(",", " ")
            else:
                # Ancien format de prix simple
                lot_info = ""
                if hasattr(self, 'resource_quantities') and self.resource_quantities:
                    if i < len(self.resource_quantities) and self.resource_quantities[i] is not None:
                        lot = self.resource_quantities[i]
                        lot_info = f" → {lot['resource']}: {lot['quantity']} unités"
                
                display = f"  - {entry:,.0f} K{lot_info}".replace(",", " ")
            
            self.price_listbox.insert(tk.END, display)
        
        self._update_sum_popup_text()
    
    def _calculate_total_resources(self):
        """Calcule les ressources totales nécessaires selon le nombre d'items à craft."""
        try:
            nb_items = int(self.qty_items_entry.get().strip())
            if nb_items <= 0:
                messagebox.showwarning("Erreur", "Le nombre d'items doit être positif.", parent=self.master)
                return
            
            # Récupérer toutes les ressources détectées
            all_resources = {}
            total_cost = 0
            
            for entry in self.current_prices:
                if isinstance(entry, dict):
                    price = entry["price"]
                    quantity_data = entry.get("quantity_data", [])
                    total_cost += price * nb_items
                    
                    for resource in quantity_data:
                        name = resource["name"]
                        qty = resource["quantity"]
                        if name in all_resources:
                            all_resources[name] += qty * nb_items
                        else:
                            all_resources[name] = qty * nb_items
                else:
                    total_cost += entry * nb_items
            
            # Ajouter les ressources auto-détectées par F9
            if hasattr(self, 'resource_quantities') and self.resource_quantities:
                for resource in self.resource_quantities:
                    if resource is not None:  # Ignorer les entrées None
                        name = resource["resource"]
                        qty = resource["quantity"]
                        if name in all_resources:
                            all_resources[name] += qty * nb_items
                        else:
                            all_resources[name] = qty * nb_items
            
            # Zone d'affichage supprimée - remplacée par popup "Voir Lots"
            # self.resources_display.config(state=tk.NORMAL)
            # self.resources_display.delete(1.0, tk.END)
            
            if all_resources:
                # Log des calculs seulement
                self._capture_log(f"📊 Calcul ressources pour {nb_items} items :")
                for resource_name, total_qty in sorted(all_resources.items()):
                    self._capture_log(f"  • {total_qty:,} x {resource_name}".replace(",", " "))
                self._capture_log(f"💰 Coût total : {total_cost:,} K".replace(",", " "))
            else:
                if self.current_prices:
                    self._capture_log(f"⚠️ Pour {nb_items} item(s): Aucune ressource détectée automatiquement")
                else:
                    self._capture_log(f"❌ Aucune ressource ajoutée")
            
            # Zone d'affichage supprimée
            # self.resources_display.config(state=tk.DISABLED)
            
        except ValueError:
            messagebox.showerror("Erreur", "Le nombre d'items doit être un nombre entier.", parent=self.master)
    
    def _show_quick_lot_calc(self):
        """Affiche le calcul de lots directement dans le popup bleu existant."""
        try:
            nb_items = int(self.qty_items_entry.get().strip())
            if nb_items <= 0:
                messagebox.showwarning("Erreur", "Le nombre d'items doit être positif.", parent=self.master)
                return
            
            # Calculer les ressources
            all_resources = {}
            
            # Ajouter les ressources auto-détectées par F9
            if hasattr(self, 'resource_quantities') and self.resource_quantities:
                for resource in self.resource_quantities:
                    if resource is not None:  # Ignorer les entrées None
                        name = resource["resource"]
                        qty = resource["quantity"]
                        all_resources[name] = qty * nb_items
            
            if not all_resources:
                messagebox.showinfo("Aucun lot", "Aucun lot détecté.\nUtilisez F9 sur les tooltips pour détecter automatiquement les lots.", parent=self.master)
                return
            
            # Mettre à jour le popup bleu existant avec les calculs
            self._update_blue_popup_with_lot_calc(nb_items, all_resources)
            
            self._capture_log(f"⚡ Calcul rapide: {nb_items} item(s) - {len(all_resources)} lots affichés")
            
        except ValueError:
            messagebox.showerror("Erreur", "Le nombre d'items doit être un nombre entier.", parent=self.master)

    def _show_lots_popup(self):
        """Affiche un popup visuel avec des rectangles colorés pour chaque lot."""
        try:
            nb_items = int(self.qty_items_entry.get().strip())
            if nb_items <= 0:
                messagebox.showwarning("Erreur", "Le nombre d'items doit être positif.", parent=self.master)
                return
            
            # Calculer les ressources
            all_resources = {}
            total_cost = 0
            
            # Ajouter les ressources auto-détectées par F9
            if hasattr(self, 'resource_quantities') and self.resource_quantities:
                for resource in self.resource_quantities:
                    if resource is not None:  # Ignorer les entrées None
                        name = resource["resource"]
                        qty = resource["quantity"]
                        all_resources[name] = qty * nb_items
            
            # Calculer le coût total
            for entry in self.current_prices:
                if isinstance(entry, dict):
                    price = entry["price"]
                    total_cost += price * nb_items
                else:
                    total_cost += entry * nb_items
            
            if not all_resources:
                messagebox.showinfo("Aucun lot", "Aucun lot détecté.\nUtilisez F9 sur les tooltips pour détecter automatiquement les lots.", parent=self.master)
                return
            
            # Créer le popup - taille adaptative selon le nombre de lots
            popup = tk.Toplevel(self.master)
            popup.title(f"📦 Lots nécessaires pour {nb_items} item(s)")
            
            # Calculer la largeur nécessaire (60px par lot + marges)
            nb_lots = len(all_resources)
            popup_width = min(900, max(400, nb_lots * 80 + 100))  # Entre 400 et 900px
            popup.geometry(f"{popup_width}x300")
            popup.resizable(True, False)
            
            # Centrer le popup
            popup.transient(self.master)
            popup.grab_set()
            
            # Header
            header = ttk.Frame(popup, padding=15)
            header.pack(fill=tk.X)
            
            ttk.Label(header, text=f"📦 Ressources pour {nb_items} item(s)", 
                     font=("Arial", 14, "bold")).pack()
            ttk.Label(header, text=f"💰 Coût total : {total_cost:,} K".replace(",", " "), 
                     font=("Arial", 11)).pack()
            
            # Zone des rectangles de lots
            lots_frame = ttk.Frame(popup, padding=20)
            lots_frame.pack(fill=tk.BOTH, expand=True)
            
            # Créer une barre horizontale de rectangles colorés
            colors = ["#ff9999", "#99ccff", "#99ff99", "#ffcc99", "#ff99ff", "#ccff99", "#ffff99", "#cc99ff"]
            
            # Frame horizontal pour tous les lots
            lots_row = tk.Frame(lots_frame)
            lots_row.pack(expand=True, fill=tk.BOTH)
            
            for i, (lot_name, quantity) in enumerate(sorted(all_resources.items())):
                # Créer un rectangle coloré pour chaque lot (plus compact)
                lot_card = tk.Frame(lots_row, bg=colors[i % len(colors)], 
                                   relief=tk.RAISED, bd=2, width=70, height=60)
                lot_card.pack(side=tk.LEFT, padx=5, pady=15)
                lot_card.pack_propagate(False)
                
                # Nom du lot
                lot_label = tk.Label(lot_card, text=lot_name, 
                                   font=("Arial", 10, "bold"), 
                                   bg=colors[i % len(colors)])
                lot_label.pack(expand=True)
                
                # Quantité
                qty_label = tk.Label(lot_card, text=f"{quantity:,}".replace(",", " "), 
                                   font=("Arial", 9), 
                                   bg=colors[i % len(colors)])
                qty_label.pack()
            
            # Bouton fermer
            close_btn = ttk.Button(popup, text="✅ Fermer", 
                                 command=popup.destroy, style="success.TButton")
            close_btn.pack(pady=15)
            
        except ValueError:
            messagebox.showerror("Erreur", "Le nombre d'items doit être un nombre valide.", parent=self.master)

    def calculate_profit(self, event=None):
        try:
            valeur_brisage_str = self.valeur_brisage_initial_entry.get().replace(" ", "")
            if not valeur_brisage_str:
                messagebox.showwarning("Donnée manquante", "Veuillez entrer une 'Valeur item test'.", parent=self.master)
                return

            craft_cost = self.current_craft_cost
            rune_value = int(valeur_brisage_str)
            profit = rune_value - craft_cost
            rentability = (profit / craft_cost) * 100 if craft_cost > 0 else float("inf")
            profit_color = self.master.style.colors.success if profit >= 0 else self.master.style.colors.danger
            renta_color = self.master.style.colors.success if rentability >= 0 else self.master.style.colors.danger
            
            self.profit_label.config(text=f"Bénéfice (item test) : {profit:,.0f} K".replace(",", " "), foreground=profit_color)
            self.renta_label.config(text=f"Rentabilité (item test) : {rentability:.2f} %", foreground=renta_color)
            
            self.lot_optimal_label.config(text="Lot Optimal (F11) :")
            self.cout_total_lot_label.config(text="Coût Total du Lot :")
            self.benefice_lot_label.config(text="Bénéfice du Lot :")
            self.gain_total_runes_label.config(text="Gain Total des Runes :")
            
            # Capturer le log du calcul de profit
            self._capture_log(f"💰 Calcul de profit : Valeur {rune_value:,} K - Coût {craft_cost:,} K = Profit {profit:,} K ({rentability:.2f}%)")

        except ValueError:
            messagebox.showerror("Erreur", "La 'Valeur item test' doit être un nombre valide.", parent=self.master)



    def _find_price_from_text(self, ocr_text: str):
        """Détection intelligente des prix avec calcul automatique des quantités."""
        lines = ocr_text.strip().splitlines()
        text_upper = ocr_text.upper()
        
        # Patterns pour détecter les prix - ORDRE IMPORTANT !
        price_patterns = [
            r'(?:PRIX\s+MOYEN|MOYEN)\s+(\d{1,3}(?:\s\d{3})*)\s*[Kk%]?',  # "PRIX MOYEN 959 K" ou "959 %"
            r'LOT\s+(\d{1,3}(?:\s\d{3})+)(?:\s*[Kk#&%]|$)',  # "LOT 33 565" (avec caractères parasites)
            r'(\d{1,3}(?:\s\d{3})+)\s*[Kk]',  # Format "34 055 K"
            r'(\d{3,})\s*[Kk]',               # Format "973 K" 
            r'(\d+)\s*[Kk]',                  # Format simple "123K"
            r'(\d{1,3}(?:\s\d{3})+)',         # Grands nombres avec espaces (fallback)
        ]
        
        # Détecter si c'est un lot
        is_lot = "LOT" in text_upper
        detected_prices = []
        lot_quantity = None
        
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
                                
                                # Bonus de confiance simple
                                if "PRIX" in line_upper and "MOYEN" in line_upper:
                                    confidence += 30
                                if "LOT" in line_upper:
                                    confidence += 20
                                
                                if "K" in line_upper:
                                    confidence += 10
                                
                                detected_prices.append((price, confidence, line.strip()))
                    except ValueError:
                        continue
        
        if not detected_prices:
            return None
        
        # Analyser les prix détectés - LOGIQUE PAR TYPE
        prix_lot = None
        prix_moyen = None
        
        if detected_prices:
            # Debug : afficher tous les prix détectés
            self._capture_log(f"🔍 Prix détectés ({len(detected_prices)}):")
            for price, conf, source in detected_prices:
                self._capture_log(f"   • {price:,} K (conf:{conf}) - '{source[:50]}'")
            
            # LOGIQUE ULTRA-SIMPLE : plus grand = prix lot, plus petit = prix moyen
            sorted_by_price = sorted(detected_prices, key=lambda x: x[0], reverse=True)
            
            if len(sorted_by_price) >= 2:
                prix_lot = sorted_by_price[0]   # Le plus grand
                prix_moyen = sorted_by_price[-1]  # Le plus petit
                self._capture_log(f"💡 Simple: {prix_lot[0]:,} K (lot) ÷ {prix_moyen[0]:,} K (unitaire)")
            elif len(sorted_by_price) == 1:
                # Un seul prix détecté
                prix_moyen = sorted_by_price[0]
        
        # Calcul intelligent de la quantité pour les lots
        if is_lot and prix_lot and prix_moyen:
            calculated_quantity = prix_lot[0] / prix_moyen[0]
            is_integer = abs(calculated_quantity - round(calculated_quantity)) < 0.01
            
            self._capture_log(f"🏷️ LOT détecté: {prix_lot[0]:,} K ÷ {prix_moyen[0]:,} K = {calculated_quantity:.2f}")
            
            if is_integer:
                quantity = round(calculated_quantity)
                self._capture_log(f"✅ Quantité calculée: {quantity} (nombre entier)")
                
                # Vérifier cohérence avec LOT détecté
                if lot_quantity and lot_quantity != quantity:
                    self._capture_log(f"⚠️ Incohérence: LOT dit {lot_quantity}, calcul dit {quantity}")
                elif lot_quantity and lot_quantity == quantity:
                    self._capture_log(f"🎯 Cohérence: LOT {lot_quantity} = calcul {quantity}")
                
                # IMPORTANT: Retourner le prix TOTAL du lot, pas l'unitaire !
                self._capture_log(f"💰 Ajout du prix total du lot: {prix_lot[0]:,} K")
                
                # NOUVEAU: Enregistrer automatiquement la quantité de ressource détectée
                self._auto_register_resource_quantity(quantity, ocr_text)
                
                return prix_lot[0], quantity
            else:
                self._capture_log(f"❌ Erreur: {calculated_quantity:.2f} n'est pas un nombre entier")
                # Retourner le prix lot en cas d'erreur
                return prix_lot[0], None
        
        # Cas normal : retourner le meilleur prix (plus élevé si lot, sinon le premier)
        if is_lot and len(detected_prices) > 1:
            # Pour les lots, prendre le plus grand prix
            best_price = max(detected_prices, key=lambda x: x[0])
            self._capture_log(f"🏷️ LOT: prix max sélectionné")
        else:
            # Sinon prendre le premier (plus haute confiance)
            best_price = max(detected_prices, key=lambda x: x[1])
        
        if is_lot:
            self._capture_log(f"🏷️ LOT détecté mais calcul impossible")
        
        self._capture_log(f"💰 Prix détecté: {best_price[0]:,} K (conf: {best_price[1]}) - '{best_price[2][:50]}'")
        return best_price[0], None

    def _load_config(self):
        try:
            cfg_path = os.path.join(_get_app_dir(), "config.json")
            if os.path.exists(cfg_path):
                with open(cfg_path, "r") as f:
                    cfg = json.load(f)
                    self.sum_popup_last_pos = cfg.get("sum_popup_pos", "+5+5")
                    self.main_window_last_pos = cfg.get("main_window_pos", "1200x720")
        except Exception: 
            self.sum_popup_last_pos = "+5+5"
            self.main_window_last_pos = "1200x720"

    def _save_config(self):
        cfg = {}
        try:
            if self.sum_popup and self.sum_popup.winfo_exists():
                cfg["sum_popup_pos"] = self.sum_popup.winfo_geometry()
            cfg["main_window_pos"] = self.master.winfo_geometry()
            cfg_path = os.path.join(_get_app_dir(), "config.json")
            with open(cfg_path, "w") as f: json.dump(cfg, f)
        except Exception as e:
            messagebox.showwarning("Erreur de Sauvegarde", f"Impossible de sauvegarder la configuration: {e}", parent=self.master)

    def _load_simulations(self):
        try:
            sims_path = os.path.join(_get_app_dir(), "simulations.json")
            if os.path.exists(sims_path):
                with open(sims_path, "r", encoding="utf-8") as f:
                    self.simulations = json.load(f)
        except Exception: self.simulations = []
        self._refresh_sim_listbox()

    def save_simulations(self):
        try:
            sims_path = os.path.join(_get_app_dir(), "simulations.json")
            with open(sims_path, "w", encoding="utf-8") as f:
                json.dump(self.simulations, f, indent=4, ensure_ascii=False)
        except Exception as exc: messagebox.showerror("Erreur sauvegarde", f"Impossible d'enregistrer :\n{exc}", parent=self.master)

    def _refresh_sim_listbox(self):
        self.simulations.sort(key=lambda s: (s.get("metier", "z"), s.get("item_name", "")))
        self.sim_listbox.delete(0, tk.END)
        for sim in self.simulations:
            star = "★" if sim.get("is_favorite", False) else " "
            metier = sim.get("metier", "N/A")
            display = f"{star} [{metier}] {sim.get('item_name', 'Sans nom')}"
            self.sim_listbox.insert(tk.END, display)

    def new_simulation(self):
        # Arrêter le timer de la simulation précédente si actif
        if self.current_sim_is_active:
            self._stop_simulation_timer()
        
        self.selected_sim_index = None
        self.item_name_entry.delete(0, tk.END)
        self.metier_combo.set("")
        self.is_fav_var.set(False)
        self.current_prices = []
        self._recalculate_and_refresh()
        self.valeur_brisage_initial_entry.delete(0, tk.END)
        self.brisage_entry.delete(0, tk.END)
        self.seuil_entry.delete(0, tk.END); self.seuil_entry.insert(0, "0")
        
        # Effacer les nouveaux champs d'apprentissage
        self.rune_focus_entry.delete(0, tk.END)
        self.taux_reel_final_entry.delete(0, tk.END)
        self.nb_objets_finaux_entry.delete(0, tk.END)
        
        # Démarrer le timer pour la nouvelle simulation
        self._start_simulation_timer()
        # Démarrer la session globale si pas encore active
        self._start_session()
        self.profit_label.config(text="Bénéfice (item test) :", foreground="black")
        self.renta_label.config(text="Rentabilité (item test) :", foreground="black")
        self.lot_optimal_label.config(text="Lot Optimal (F11) :", foreground="black")
        self.cout_total_lot_label.config(text="Coût Total du Lot :", foreground="black")
        self.benefice_lot_label.config(text="Bénéfice du Lot :", foreground="black")
        self.gain_total_runes_label.config(text="Gain Total des Runes :", foreground="black")
        
        self.sim_listbox.selection_clear(0, tk.END)

    def save_simulation(self):
        if not self.item_name_entry.get().strip():
            messagebox.showerror("Erreur", "Donne un nom à la simulation.", parent=self.master)
            return
        results = {
            "profit_1_item": self.profit_label.cget("text"), 
            "renta_1_item": self.renta_label.cget("text"),
            "lot_optimal": self.lot_optimal_label.cget("text"),
            "cout_total_lot": self.cout_total_lot_label.cget("text"),
            "benefice_lot": self.benefice_lot_label.cget("text"),
            "gain_total_runes": self.gain_total_runes_label.cget("text")
        }
        # Convertir les prix au format simple pour la compatibilité
        simplified_prices = []
        for entry in self.current_prices:
            if isinstance(entry, dict):
                simplified_prices.append(entry["price"])
            else:
                simplified_prices.append(entry)
        
        sim = {
            "item_name": self.item_name_entry.get(), "metier": self.metier_combo.get(), "is_favorite": self.is_fav_var.get(),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "craft_cost": self.current_craft_cost,
            "resource_prices": simplified_prices,
            "resource_prices_extended": self.current_prices,  # Format complet avec quantités
            "valeur_brisage_initial": self.valeur_brisage_initial_entry.get(),
            "brisage_percent": self.brisage_entry.get(), "results": results,
            "seuil_value": self.seuil_entry.get()
        }
        if self.selected_sim_index is not None: self.simulations[self.selected_sim_index] = sim
        else: self.simulations.append(sim)
        self.save_simulations()
        self._refresh_sim_listbox()
        messagebox.showinfo("Sauvegarde", "Simulation sauvegardée !", parent=self.master)

    def _on_sim_select(self, event=None):
        idxs = self.sim_listbox.curselection()
        if not idxs: return
        idx = idxs[0]
        self.selected_sim_index = idx
        sim = self.simulations[idx]
        self.new_simulation()
        self.selected_sim_index = idx
        self.item_name_entry.insert(0, sim.get("item_name", ""))
        self.metier_combo.set(sim.get("metier", ""))
        self.is_fav_var.set(sim.get("is_favorite", False))
        # Charger le format étendu si disponible, sinon l'ancien format
        extended_prices = sim.get("resource_prices_extended", [])
        if extended_prices:
            self.current_prices = extended_prices
        else:
            self.current_prices = sim.get("resource_prices", [])
        self._recalculate_and_refresh()
        self.valeur_brisage_initial_entry.insert(0, sim.get("valeur_brisage_initial", ""))
        self.brisage_entry.insert(0, sim.get("brisage_percent", ""))
        self.seuil_entry.delete(0, tk.END); self.seuil_entry.insert(0, sim.get("seuil_value", "0"))

        
        results = sim.get("results", {})
        profit_text = results.get("profit_1_item", "Bénéfice (1 item) :")
        renta_text = results.get("renta_1_item", "Rentabilité (1 item) :")
        lot_text = results.get("lot_optimal", "Lot Optimal (F11) :")
        cout_lot_text = results.get("cout_total_lot", "Coût Total du Lot :")
        benefice_lot_text = results.get("benefice_lot", "Bénéfice du Lot :")
        gain_total_text = results.get("gain_total_runes", "Gain Total des Runes :")
        
        profit_color = self.master.style.colors.danger if "-" in profit_text else self.master.style.colors.success
        renta_color = self.master.style.colors.danger if "-" in renta_text else self.master.style.colors.success
        lot_color = self.master.style.colors.danger if "-" in benefice_lot_text else self.master.style.colors.success
        
        self.profit_label.config(text=profit_text, foreground=profit_color)
        self.renta_label.config(text=renta_text, foreground=renta_color)
        self.lot_optimal_label.config(text=lot_text, foreground=lot_color)
        self.cout_total_lot_label.config(text=cout_lot_text, foreground="blue")
        self.benefice_lot_label.config(text=benefice_lot_text, foreground=lot_color)
        self.gain_total_runes_label.config(text=gain_total_text, foreground=self.master.style.colors.success)

    def _delete_simulation(self):
        if self.selected_sim_index is None:
            messagebox.showwarning("Aucune sélection", "Veuillez sélectionner une simulation.", parent=self.master)
            return
        name = self.simulations[self.selected_sim_index].get("item_name", "Cette simulation")
        if messagebox.askyesno("Confirmation", f"Sûr de supprimer '{name}' ?", parent=self.master):
            del self.simulations[self.selected_sim_index]
            self.save_simulations()
            self._refresh_sim_listbox()
            self.new_simulation()

    def _toggle_favorite(self):
        """Basculer le statut favoris de la simulation sélectionnée."""
        if self.selected_sim_index is None:
            messagebox.showwarning("Aucune sélection", "Veuillez sélectionner une simulation.", parent=self.master)
            return
        
        sim = self.simulations[self.selected_sim_index]
        current_fav = sim.get("is_favorite", False)
        sim["is_favorite"] = not current_fav
        
        name = sim.get("item_name", "Cette simulation")
        status = "ajouté aux" if not current_fav else "retiré des"
        messagebox.showinfo("Favoris", f"'{name}' {status} favoris !", parent=self.master)
        
        self.save_simulations()
        self._refresh_sim_listbox()

    def _save_learning_data(self):
        """Sauvegarde les données d'apprentissage automatique."""
        try:
            # Récupérer les données actuelles
            item_name = self.item_name_entry.get().strip() or "Item sans nom"
            coeff_depart = self.brisage_entry.get().strip()
            valeur_depart = self.valeur_brisage_initial_entry.get().strip()
            rune_focus = self.rune_focus_entry.get().strip()
            taux_reel = self.taux_reel_final_entry.get().strip()
            nb_objets = self.nb_objets_finaux_entry.get().strip()
            
            # Vérifications
            if not coeff_depart or not taux_reel or not nb_objets:
                messagebox.showwarning("Données manquantes", 
                                     "Veuillez remplir au minimum :\n• Coeff. item test\n• Taux final réel\n• Nb objets finaux", 
                                     parent=self.master)
                return
            
            try:
                coeff_depart_float = float(coeff_depart.replace(",", "."))
                taux_reel_float = float(taux_reel.replace(",", "."))
                nb_objets_int = int(nb_objets)
                valeur_depart_int = int(valeur_depart.replace(" ", "")) if valeur_depart else 0
            except ValueError:
                messagebox.showerror("Erreur", "Vérifiez que les valeurs numériques sont correctes.", parent=self.master)
                return
            
            # Calculer la décroissance observée
            decroissance_observee = (coeff_depart_float - taux_reel_float) / nb_objets_int
            
            # Préparer les données d'apprentissage
            learning_data = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "item_name": item_name,
                "rune_focus": rune_focus if rune_focus.strip() else "Non spécifié",
                "coeff_depart": coeff_depart_float,
                "taux_final_reel": taux_reel_float,
                "nb_objets_finaux": nb_objets_int,
                "valeur_depart": valeur_depart_int,
                "cout_craft": self.current_craft_cost,
                "decroissance_points_par_item": decroissance_observee,
                "metier": self.metier_combo.get()
            }
            
            # Charger les données existantes
            learning_file = "learning_data.json"
            try:
                with open(learning_file, "r", encoding="utf-8") as f:
                    all_learning_data = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                all_learning_data = []
            
            # Ajouter les nouvelles données
            all_learning_data.append(learning_data)
            
            # Sauvegarder
            with open(learning_file, "w", encoding="utf-8") as f:
                json.dump(all_learning_data, f, indent=2, ensure_ascii=False)
            
            # *** AUTO-CALIBRATION AUTOMATIQUE ***
            rapport_calibration = auto_learning.auto_calibrate(learning_data)
            
            # Message de confirmation avec résumé et calibration
            message = f"✅ Test enregistré !\n\n"
            message += f"📊 Résumé :\n"
            message += f"• {coeff_depart_float}% → {taux_reel_float}% en {nb_objets_int} items\n"
            message += f"• Décroissance : {decroissance_observee:.3f} points/item\n"
            message += f"• Rune : {learning_data['rune_focus']}\n\n"
            
            # Rapport d'auto-calibration
            message += f"🧠 Auto-Calibration :\n"
            message += f"• Prédiction avant : {rapport_calibration['decroissance_predite_avant']:.3f} pts/item\n"
            message += f"• Erreur avant : {rapport_calibration['erreur_pourcentage_avant']:.1f}%\n"
            
            if rapport_calibration['ajustement_effectue']:
                message += f"• ✅ Formule ajustée automatiquement !\n"
                message += f"• Prédiction après : {rapport_calibration['decroissance_predite_apres']:.3f} pts/item\n"
                message += f"• Erreur après : {rapport_calibration['erreur_pourcentage_apres']:.1f}%\n"
                message += f"• 🎯 Précision améliorée !\n"
            else:
                message += f"• ✅ Formule déjà précise (erreur < 5%)\n"
            
            message += f"\n🧠 Total tests IA : {len(all_learning_data)}"
            
            messagebox.showinfo("Apprentissage IA", message, parent=self.master)
            
            # Effacer les champs de résultats pour le prochain test
            self.taux_reel_final_entry.delete(0, tk.END)
            self.nb_objets_finaux_entry.delete(0, tk.END)
            
            # Log de l'enregistrement
            self._capture_log(f"🧠 Test IA enregistré : {coeff_depart_float}% → {taux_reel_float}% en {nb_objets_int} items ({decroissance_observee:.3f} pts/item)")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible d'enregistrer les données d'apprentissage :\n{e}", parent=self.master)

    def _show_bilan_final(self):
        """Affiche le popup de saisie du bilan final de session avec auto-remplissage"""
        try:
            # Récupérer TOUTES les données actuelles pour pré-remplir
            current_data = {}
            
            # === DONNÉES FINANCIÈRES ===
            if hasattr(self, 'current_prices') and self.current_prices:
                current_data['cout_total'] = sum(self.current_prices)
                # Calculer le coût des ressources basé sur nb_objets × prix_par_craft
                try:
                    nb_objets = int(self.nb_objets_finaux_entry.get() or 0)
                    if nb_objets > 0 and self.current_craft_cost > 0:
                        current_data['cout_ressources'] = nb_objets * self.current_craft_cost * 1000  # nb_craft × prix_par_craft
                    else:
                        current_data['cout_ressources'] = sum(self.current_prices)  # Fallback
                except:
                    current_data['cout_ressources'] = sum(self.current_prices)  # Fallback
            
            # === COEFFICIENT DE DÉPART ===
            try:
                coeff_actuel = self.brisage_entry.get().strip()
                if coeff_actuel:
                    current_data['coeff_initial'] = float(coeff_actuel.replace(",", "."))
            except:
                pass
            
            # === VALEUR DES RUNES (calculée automatiquement) ===
            try:
                # Récupérer la valeur actuelle affichée dans l'interface
                if hasattr(self, 'gain_total_runes_label'):
                    gain_text = self.gain_total_runes_label.cget("text")
                    # Extraire le montant du texte (format : "💎 Gain Total : 1,234 K")
                    import re
                    match = re.search(r'([\d,\s]+)\s*K', gain_text)
                    if match:
                        gain_str = match.group(1).replace(',', '').replace(' ', '')
                        current_data['valeur_runes'] = float(gain_str) * 1000  # Convertir en kamas
            except:
                pass
            
            # === DONNÉES DERNIÈRE SIMULATION ===
            try:
                # Récupérer les données du dernier calcul F11 si disponible
                if hasattr(self, 'last_calculation_result'):
                    result = self.last_calculation_result
                    if 'gain_total_runes' in result:
                        current_data['valeur_runes'] = result['gain_total_runes']
                    if 'cout_total_lot' in result:
                        current_data['cout_ressources'] = result['cout_total_lot']
                    if 'nombre_optimal' in result:
                        current_data['nb_objets'] = result['nombre_optimal']
            except:
                pass
            
            # === COEFFICIENT FINAL (basé sur les résultats IA) ===
            try:
                # Si on a des données d'apprentissage récentes, suggérer le coefficient final
                taux_final = self.taux_reel_final_entry.get().strip()
                if taux_final:
                    current_data['coeff_final'] = float(taux_final.replace(",", "."))
            except:
                pass
            
            # === NOMBRE D'OBJETS ===
            try:
                nb_objets = self.nb_objets_finaux_entry.get().strip()
                if nb_objets:
                    current_data['nb_objets'] = int(nb_objets)
            except:
                pass
                
            # === DONNÉES TEMPORELLES ===
            session_duration = self._get_session_duration_minutes()
            sim_duration = self._get_current_simulation_duration_minutes()
            
            current_data['temps_session'] = session_duration
            current_data['temps_simulation'] = sim_duration
            
            # === ITEM ET RUNE FOCUS ===
            try:
                item_name = self.item_name_entry.get().strip()
                if item_name:
                    current_data['item_name'] = item_name
                    
                rune_focus = self.rune_focus_entry.get().strip()
                if rune_focus:
                    current_data['rune_focus'] = rune_focus
            except:
                pass
            
            # Log des données récupérées pour debug
            self._capture_log(f"📋 Pré-remplissage bilan avec : {len(current_data)} données récupérées")
            
            # Ouvrir le popup de bilan avec toutes les données
            BilanFinalPopup(self.master, current_data, self._process_bilan_final)
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible d'ouvrir le bilan final :\n{e}", parent=self.master)

    def _process_bilan_final(self, bilan_data):
        """Traite les données du bilan final et alimente l'IA"""
        try:
            # Sauvegarder le bilan
            self._save_bilan_to_file(bilan_data)
            
            # Alimenter l'IA avec les vraies données
            self._feed_ai_with_bilan(bilan_data)
            
            # Afficher confirmation
            profit = bilan_data.get('profit_net', 0)
            rentabilite = bilan_data.get('rentabilite_horaire', 0)
            
            messagebox.showinfo("Bilan Enregistré", 
                               f"✅ Bilan sauvegardé avec succès !\n\n"
                               f"💰 Profit net : {profit:,.0f} K\n"
                               f"⏱️ Rentabilité : {rentabilite:,.0f} K/h\n\n"
                               f"🧠 Données transmises à l'IA pour améliorer les prédictions !", 
                               parent=self.master)
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du traitement du bilan :\n{e}", parent=self.master)

    def _save_bilan_to_file(self, bilan_data):
        """Sauvegarde le bilan dans un fichier JSON"""
        try:
            bilans_file = "bilans_sessions.json"
            
            # Charger les bilans existants
            if os.path.exists(bilans_file):
                with open(bilans_file, 'r', encoding='utf-8') as f:
                    bilans = json.load(f)
            else:
                bilans = []
            
            # Ajouter le nouveau bilan
            bilans.append(bilan_data)
            
            # Sauvegarder
            with open(bilans_file, 'w', encoding='utf-8') as f:
                json.dump(bilans, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            raise Exception(f"Erreur sauvegarde bilan : {e}")

    def _feed_ai_with_bilan(self, bilan_data):
        """Alimente le système d'apprentissage avec les données réelles du bilan (ADAPTATION AVANCÉE)"""
        try:
            # Utiliser la nouvelle méthode d'adaptation avancée
            adaptation_result = auto_learning.adapt_formula_from_bilan(bilan_data)
            
            if adaptation_result.get("status") == "success":
                # Récupérer les statistiques d'adaptation
                erreur = adaptation_result.get("erreur_relative", 0)
                confiance = adaptation_result.get("confiance", 0)
                zones_mod = adaptation_result.get("zones_modifiees", 0)
                
                # Log détaillé de l'adaptation
                self._capture_log(f"🧠 ADAPTATION IA AVANCÉE :")
                self._capture_log(f"   📊 Erreur relative : {erreur:.1f}%")
                self._capture_log(f"   🎯 Confiance : {confiance:.1f}%")
                self._capture_log(f"   🔧 Zones modifiées : {zones_mod}")
                
                # Aussi utiliser l'ancienne méthode pour compatibilité
                coeff_initial = bilan_data.get('coeff_initial', 0)
                coeff_final = bilan_data.get('coeff_final', 0)
                nb_objets = bilan_data.get('nb_objets', 1)
                
                # La méthode adapt_formula_from_bilan gère déjà tout l'apprentissage
                self._capture_log(f"   ✅ Bilan intégré : {coeff_initial}% → {coeff_final}% en {nb_objets} objets")
                    
            else:
                error_msg = adaptation_result.get("message", "Erreur inconnue")
                self._capture_log(f"⚠️ Échec adaptation IA : {error_msg}")
                
                # Fallback sur l'ancienne méthode
                coeff_initial = bilan_data.get('coeff_initial', 0)
                coeff_final = bilan_data.get('coeff_final', 0)
                nb_objets = bilan_data.get('nb_objets', 1)
                
                # Pas de fallback nécessaire, la méthode avancée gère tout
                self._capture_log(f"🧠 Fallback - Données sauvegardées pour analyse future")
                
        except Exception as e:
            self._capture_log(f"⚠️ Erreur intégration IA : {e}")

    # === MÉTHODES DE GESTION DU TIMER SESSION ===
    
    def _start_session(self):
        """Démarre une nouvelle session de brisage"""
        if not self.session_is_active:
            self.session_start_time = time.time()
            self.session_last_activity = time.time()
            self.session_is_active = True
            self.session_paused_time = 0
            self._capture_log("⏱️ Session de brisage démarrée")
            
    def _update_activity(self):
        """Met à jour la dernière activité (à appeler lors d'actions utilisateur)"""
        if self.session_is_active:
            current_time = time.time()
            
            # Si plus de 10 minutes d'inactivité, considérer comme pause
            if self.session_last_activity and (current_time - self.session_last_activity) > 600:  # 10 min
                pause_duration = current_time - self.session_last_activity
                self.session_paused_time += pause_duration
                self._capture_log(f"⏸️ Pause détectée : {pause_duration/60:.1f} min")
                
            self.session_last_activity = current_time
            
    def _get_session_duration_minutes(self):
        """Retourne la durée effective de la session en minutes (sans les pauses)"""
        if not self.session_start_time:
            return 0
            
        if self.session_is_active:
            # Temps total depuis le début
            total_time = time.time() - self.session_start_time
            # Moins le temps en pause
            effective_time = total_time - self.session_paused_time
            
            # Vérifier si on est actuellement en pause (plus de 10 min sans activité)
            if self.session_last_activity and (time.time() - self.session_last_activity) > 600:
                current_pause = time.time() - self.session_last_activity
                effective_time -= current_pause
                
            return max(0, effective_time / 60)  # en minutes
        else:
            return self.session_total_time / 60
            
    def _end_session(self):
        """Termine la session actuelle"""
        if self.session_is_active:
            self.session_total_time = (time.time() - self.session_start_time) - self.session_paused_time
            self.session_is_active = False
            duration_min = self.session_total_time / 60
            self._capture_log(f"🏁 Session terminée : {duration_min:.1f} min effectives")
            return duration_min
        return 0

    # === MÉTHODES DE GESTION DU TIMER PAR SIMULATION ===
    
    def _start_simulation_timer(self):
        """Démarre le timer pour la simulation actuelle"""
        self.current_sim_start_time = time.time()
        self.current_sim_paused_time = 0
        self.current_sim_is_active = True
        self._capture_log("⏱️ Timer simulation démarré")
        
    def _pause_simulation_timer(self):
        """Met en pause le timer de simulation"""
        if self.current_sim_is_active and self.current_sim_start_time:
            pause_start = time.time()
            elapsed = pause_start - self.current_sim_start_time - self.current_sim_paused_time
            self.current_sim_paused_time += elapsed
            self._capture_log(f"⏸️ Timer simulation mis en pause après {elapsed/60:.1f} min")
    
    def _resume_simulation_timer(self):
        """Reprend le timer de simulation"""
        if self.current_sim_is_active:
            self._capture_log("▶️ Timer simulation repris")
    
    def _get_current_simulation_duration_minutes(self):
        """Retourne la durée de la simulation actuelle en minutes"""
        if not self.current_sim_start_time or not self.current_sim_is_active:
            return 0
            
        elapsed_total = time.time() - self.current_sim_start_time
        elapsed_effective = elapsed_total - self.current_sim_paused_time
        return max(0, elapsed_effective / 60)
    
    def _stop_simulation_timer(self):
        """Arrête le timer de simulation et retourne la durée"""
        if self.current_sim_is_active and self.current_sim_start_time:
            duration_minutes = self._get_current_simulation_duration_minutes()
            self.current_sim_is_active = False
            self._capture_log(f"🏁 Simulation terminée : {duration_minutes:.1f} min")
            return duration_minutes
        return 0

    # === MÉTHODES DE GESTION DES KPI TEMPS RÉEL ===
    
    def _update_session_kpis(self):
        """Met à jour les KPI temps réel dans l'en-tête"""
        try:
            # Calcul gains par heure
            session_duration_hours = self._get_session_duration_minutes() / 60
            if session_duration_hours > 0:
                profit_per_hour = self.session_total_profit / session_duration_hours
                
                if profit_per_hour >= 0:
                    self.kpi_profit_label.config(text=f"💰 +{profit_per_hour:,.0f} K/h", fg="#27ae60")
                else:
                    self.kpi_profit_label.config(text=f"💰 {profit_per_hour:,.0f} K/h", fg="#e74c3c")
            else:
                self.kpi_profit_label.config(text="💰 — K/h", fg="#95a5a6")
            
            # Streak
            if self.current_streak > 0:
                self.kpi_streak_label.config(text=f"🔥 {self.current_streak}", fg="#e67e22")
                if self.current_streak >= 5:
                    self.kpi_streak_label.config(fg="#f39c12")  # Orange intense
                if self.current_streak >= 10:
                    self.kpi_streak_label.config(fg="#e74c3c")  # Rouge = on fire !
            else:
                self.kpi_streak_label.config(text="🔥 0", fg="#95a5a6")
            
            # Items
            self.kpi_items_label.config(text=f"📦 {self.session_items_crafted} items")
            
        except Exception as e:
            self._capture_log(f"⚠️ Erreur mise à jour KPI : {e}")
    
    def _record_session_result(self, profit_amount, items_count=1, success=True):
        """Enregistre un résultat de session pour les KPI"""
        try:
            self.session_total_profit += profit_amount
            self.session_items_crafted += items_count
            
            # Gestion du streak
            if success:
                if self.last_result_success != False:  # Continue ou démarre un streak
                    self.current_streak += 1
                else:  # Redémarre un streak après un échec
                    self.current_streak = 1
                    
                # Nouveau record ?
                if self.current_streak > self.best_streak:
                    self.best_streak = self.current_streak
                    self._capture_log(f"🏆 NOUVEAU RECORD STREAK : {self.best_streak} !")
                    
            else:  # Échec
                if self.current_streak > 0:
                    self._capture_log(f"💔 Streak brisé à {self.current_streak}")
                self.current_streak = 0
                
            self.last_result_success = success
            self._update_session_kpis()
            
        except Exception as e:
            self._capture_log(f"⚠️ Erreur enregistrement résultat : {e}")

    # === RACCOURCIS CLAVIER ===
    
    def _setup_keyboard_shortcuts(self):
        """Configure les raccourcis clavier pour l'application"""
        try:
            # Raccourcis principaux
            self.master.bind("<Control-n>", lambda e: self.new_simulation())  # Ctrl+N = Nouvelle simulation
            self.master.bind("<Control-s>", lambda e: self.save_simulation())  # Ctrl+S = Sauvegarder
            self.master.bind("<Control-b>", lambda e: self._show_bilan_final())  # Ctrl+B = Bilan final
            self.master.bind("<Control-l>", lambda e: self.show_log())  # Ctrl+L = Log
            self.master.bind("<Control-d>", lambda e: self._show_session_stats())  # Ctrl+D = Dashboard stats
            
            # Raccourcis de navigation
            self.master.bind("<Control-Up>", lambda e: self._select_previous_simulation())  # Ctrl+↑ = Simulation précédente
            self.master.bind("<Control-Down>", lambda e: self._select_next_simulation())  # Ctrl+↓ = Simulation suivante
            self.master.bind("<Delete>", lambda e: self._delete_selected_simulation())  # Del = Supprimer simulation
            
            # Raccourcis de calcul
            self.master.bind("<F5>", lambda e: self._recalculate_and_refresh())  # F5 = Recalculer
            
            # Focus sur l'application pour que les raccourcis fonctionnent
            self.master.focus_set()
            
            self._capture_log("⌨️ Raccourcis clavier configurés (Ctrl+N, Ctrl+S, Ctrl+B, Ctrl+L, Ctrl+D, F5)")
            
        except Exception as e:
            self._capture_log(f"⚠️ Erreur configuration raccourcis : {e}")
    
    def _select_previous_simulation(self):
        """Sélectionne la simulation précédente"""
        try:
            current = self.sim_listbox.curselection()
            if current:
                prev_index = max(0, current[0] - 1)
                self.sim_listbox.selection_clear(0, tk.END)
                self.sim_listbox.selection_set(prev_index)
                self.sim_listbox.activate(prev_index)
                self._on_simulation_select(None)
        except Exception:
            pass
    
    def _select_next_simulation(self):
        """Sélectionne la simulation suivante"""
        try:
            current = self.sim_listbox.curselection()
            if current:
                next_index = min(self.sim_listbox.size() - 1, current[0] + 1)
                self.sim_listbox.selection_clear(0, tk.END)
                self.sim_listbox.selection_set(next_index)
                self.sim_listbox.activate(next_index)
                self._on_simulation_select(None)
        except Exception:
            pass
    
    def _delete_selected_simulation(self):
        """Supprime la simulation sélectionnée avec raccourci clavier"""
        try:
            current = self.sim_listbox.curselection()
            if current and messagebox.askyesno("Supprimer", "Supprimer cette simulation ?", parent=self.master):
                self.selected_sim_index = current[0]
                self._delete_simulation()
        except Exception:
            pass

    def _show_session_stats(self):
        """Affiche le dashboard de statistiques de session détaillées"""
        try:
            SessionStatsPopup(self.master, self)
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible d'ouvrir les statistiques :\n{e}", parent=self.master)

    # === SYSTÈME DE NOTIFICATIONS INTELLIGENTES ===
    
    def _show_smart_notification(self, message, notification_type="info", duration=4000):
        """Affiche une notification toast intelligente"""
        if not self.notifications_enabled:
            return
            
        # Éviter le spam (max 1 notification toutes les 2 secondes)
        current_time = time.time()
        if current_time - self.last_notification_time < 2:
            return
            
        try:
            SmartToastNotification(self.master, message, notification_type, duration)
            self.last_notification_time = current_time
            self.notification_history.append({
                "time": current_time,
                "message": message,
                "type": notification_type
            })
            
            # Garder seulement les 10 dernières notifications
            if len(self.notification_history) > 10:
                self.notification_history.pop(0)
                
        except Exception as e:
            self._capture_log(f"⚠️ Erreur notification : {e}")
    
    def _check_smart_triggers(self):
        """Vérifie les conditions pour déclencher des notifications intelligentes"""
        try:
            session_duration = self._get_session_duration_minutes()
            
            # Notification streak
            if self.current_streak == 5:
                self._show_smart_notification("Série de 5 succès ! Tu es en feu 🔥", "achievement")
            elif self.current_streak == 10:
                self._show_smart_notification("INCROYABLE ! 10 succès consécutifs !", "achievement")
            elif self.current_streak >= 15:
                self._show_smart_notification(f"LÉGENDAIRE ! {self.current_streak} succès d'affilée !", "achievement")
            
            # Notification rentabilité
            if session_duration > 30:  # Après 30 min
                profit_per_hour = (self.session_total_profit * 60) / session_duration
                if profit_per_hour > 5000:
                    self._show_smart_notification(f"Excellent rythme ! {profit_per_hour:,.0f} K/h", "success")
                elif profit_per_hour < -1000:
                    self._show_smart_notification("Attention aux pertes ! Considère baisser tes risques", "warning")
            
            # Notification temps de session
            if session_duration == 60:  # 1h exactement
                self._show_smart_notification("1 heure de session ! Pense à faire une pause", "info")
            elif session_duration == 120:  # 2h
                self._show_smart_notification("2 heures ! Une pause s'impose 😴", "warning")
            
            # Notification IA
            learning_data_count = len(auto_learning.load_learning_data()) if hasattr(auto_learning, 'load_learning_data') else 0
            if learning_data_count == 5:
                self._show_smart_notification("L'IA a assez de données ! Précision améliorée", "success")
            elif learning_data_count == 20:
                self._show_smart_notification("IA Expert ! Prédictions ultra-précises", "achievement")
                
        except Exception as e:
            self._capture_log(f"⚠️ Erreur vérification triggers : {e}")
    
    def _record_session_result_enhanced(self, profit_amount, items_count=1, success=True):
        """Version améliorée avec notifications intelligentes"""
        # Appeler l'ancienne méthode
        self._record_session_result(profit_amount, items_count, success)
        
        # Vérifier les triggers pour notifications
        self._check_smart_triggers()

    def _on_close(self):
        if messagebox.askyesno("Quitter", "Es-tu sûr de vouloir quitter ?", parent=self.master):
            self._save_config()
            try: self.master.destroy()
            except Exception: pass



def main():
    pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_PATH
    root = ttk.Window(themename="flatly")
    try:
        pytesseract.get_tesseract_version()
    except Exception as e:
        messagebox.showerror("Erreur Tesseract", f"Tesseract non trouvé ou erreur:\n{e}\n\nVérifie TESSERACT_PATH dans config.py.", parent=root)
        root.destroy()
        sys.exit(1)
    app = ForgemagieUltimateApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
