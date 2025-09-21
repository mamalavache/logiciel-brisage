#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test du popup de bilan final pour vérifier la mise à jour automatique
"""

import tkinter as tk
from tkinter import messagebox
import sys
sys.path.append('.')
from forgemagie_ultimate import BilanFinalPopup

def test_bilan_popup():
    """Test du popup de bilan final"""
    
    # Données de test
    test_data = {
        'coeff_initial': 200.0,
        'cout_ressources': 220000,  # 220 K en kamas
        'valeur_runes': 7211128000,  # 7,211,128 K en kamas
        'nb_objets': 10,
        'temps_session': 60
    }
    
    print("🧪 TEST DU POPUP DE BILAN FINAL")
    print("="*50)
    print(f"Données de test:")
    print(f"  - Coeff initial: {test_data['coeff_initial']}%")
    print(f"  - Coût ressources: {test_data['cout_ressources']} kamas ({test_data['cout_ressources']/1000} K)")
    print(f"  - Valeur runes: {test_data['valeur_runes']} kamas ({test_data['valeur_runes']/1000} K)")
    print(f"  - Nb objets: {test_data['nb_objets']}")
    print()
    
    # Calculer le prix unitaire attendu
    prix_unitaire_attendu = test_data['cout_ressources'] / test_data['nb_objets'] / 1000
    print(f"💰 Prix unitaire attendu: {prix_unitaire_attendu:.0f} K")
    print()
    
    # Créer la fenêtre de test
    root = tk.Tk()
    root.withdraw()  # Cacher la fenêtre principale
    
    def on_bilan_saved(bilan_data):
        """Callback quand le bilan est sauvegardé"""
        print("✅ BILAN SAUVEGARDÉ:")
        print(f"  - Coeff initial: {bilan_data.get('coeff_initial', 'N/A')}")
        print(f"  - Coeff final: {bilan_data.get('coeff_final', 'N/A')}")
        print(f"  - Coût ressources: {bilan_data.get('cout_ressources', 'N/A')} K")
        print(f"  - Valeur runes: {bilan_data.get('valeur_runes', 'N/A')} K")
        print(f"  - Nb objets: {bilan_data.get('nb_objets', 'N/A')}")
        print(f"  - Profit net: {bilan_data.get('profit_net', 'N/A')} K")
        root.quit()
    
    # Créer le popup
    popup = BilanFinalPopup(root, test_data, on_bilan_saved)
    
    print("📋 POPUP CRÉÉ - Vérification des valeurs initiales:")
    
    # Vérifier les valeurs initiales
    if hasattr(popup, 'vars'):
        print(f"  - Coeff initial: {popup.vars.get('coeff_initial', 'N/A').get()}")
        print(f"  - Coût ressources: {popup.vars.get('cout_ressources', 'N/A').get()}")
        print(f"  - Valeur runes: {popup.vars.get('valeur_runes', 'N/A').get()}")
        print(f"  - Nb objets: {popup.vars.get('nb_objets', 'N/A').get()}")
    
    if hasattr(popup, 'calc_quantity_var'):
        print(f"  - Quantité calculatrice: {popup.calc_quantity_var.get()}")
    
    if hasattr(popup, 'calc_unit_price_var'):
        print(f"  - Prix unitaire calculatrice: {popup.calc_unit_price_var.get()}")
    
    print()
    print("🔍 INSTRUCTIONS DE TEST:")
    print("1. Modifiez le 'Nombre d'objets brisés'")
    print("2. Vérifiez si le 'Coût total ressources' se met à jour")
    print("3. Vérifiez si la calculatrice se synchronise")
    print("4. Cliquez sur 'Enregistrer' pour terminer le test")
    print()
    
    # Lancer la boucle principale
    root.mainloop()

if __name__ == "__main__":
    test_bilan_popup()
