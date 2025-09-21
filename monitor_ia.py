#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Monitoring de l'IA - Analyse des données et cohérence
"""

import json
import os
from datetime import datetime
import sys

def analyze_bilans():
    """Analyse les bilans finaux pour vérifier la cohérence"""
    print("📊 ANALYSE DES BILANS FINAUX")
    print("=" * 50)
    
    try:
        if not os.path.exists("bilans_sessions.json"):
            print("❌ Aucun bilan trouvé")
            return
            
        with open("bilans_sessions.json", "r", encoding="utf-8") as f:
            bilans = json.load(f)
        
        print(f"📚 Nombre de bilans : {len(bilans)}")
        
        for i, bilan in enumerate(bilans, 1):
            print(f"\n🔍 BILAN #{i}")
            print(f"   📅 Date : {bilan.get('timestamp', 'N/A')}")
            print(f"   🎯 Coefficient : {bilan.get('coeff_initial', 0)}% → {bilan.get('coeff_final', 0)}%")
            print(f"   📦 Objets : {bilan.get('nb_objets', 0)}")
            print(f"   💰 Coût : {bilan.get('cout_ressources', 0):,.0f} K")
            print(f"   💎 Runes : {bilan.get('valeur_runes', 0):,.0f} K")
            print(f"   📈 Profit : {bilan.get('profit_net', 0):,.0f} K")
            print(f"   ⏱️ Temps : {bilan.get('temps_session', 0):.1f} min")
            
            # Calculs de cohérence
            decroissance = (bilan.get('coeff_initial', 0) - bilan.get('coeff_final', 0)) / max(bilan.get('nb_objets', 1), 1)
            rentabilite = (bilan.get('profit_net', 0) / max(bilan.get('cout_ressources', 1), 1)) * 100
            
            print(f"   📉 Décroissance : {decroissance:.3f} pts/item")
            print(f"   📊 Rentabilité : {rentabilite:.1f}%")
            
            # Alertes de cohérence
            alerts = []
            if decroissance < 0:
                alerts.append("⚠️ Décroissance négative (coefficient a augmenté)")
            if decroissance > 10:
                alerts.append("⚠️ Décroissance très élevée (>10 pts/item)")
            if bilan.get('nb_objets', 0) == 0:
                alerts.append("❌ Aucun objet brisé")
            if rentabilite < -50:
                alerts.append("🚨 Perte énorme (>50%)")
                
            if alerts:
                print(f"   🚨 ALERTES : {', '.join(alerts)}")
            else:
                print(f"   ✅ Données cohérentes")
                
    except Exception as e:
        print(f"❌ Erreur : {e}")

def analyze_learning_data():
    """Analyse les données d'apprentissage IA"""
    print("\n🧠 ANALYSE DES DONNÉES D'APPRENTISSAGE")
    print("=" * 50)
    
    try:
        if not os.path.exists("learning_data.json"):
            print("❌ Aucune donnée d'apprentissage")
            return
            
        with open("learning_data.json", "r", encoding="utf-8") as f:
            learning = json.load(f)
            
        print(f"📚 Nombre d'entrées : {len(learning)}")
        
        # Statistiques globales
        coeffs_depart = [float(l.get('coeff_depart', 0)) for l in learning]
        decroissances = [float(l.get('decroissance_points_par_item', 0)) for l in learning]
        
        if coeffs_depart and decroissances:
            print(f"\n📊 STATISTIQUES :")
            print(f"   🎯 Coefficients : {min(coeffs_depart):.0f}% - {max(coeffs_depart):.0f}%")
            print(f"   📉 Décroissance : {min(decroissances):.3f} - {max(decroissances):.3f} pts/item")
            print(f"   📈 Moyenne décroissance : {sum(decroissances)/len(decroissances):.3f} pts/item")
        
        # Détail par entrée
        for i, entry in enumerate(learning, 1):
            print(f"\n🔬 ENTRÉE #{i}")
            print(f"   📅 {entry.get('timestamp', 'N/A')}")
            print(f"   🎯 {entry.get('coeff_depart', 0)}% → {entry.get('taux_final_reel', 0)}%")
            print(f"   📦 {entry.get('nb_objets_finaux', 0)} objets")
            print(f"   📉 {entry.get('decroissance_points_par_item', 0):.3f} pts/item")
            print(f"   🏷️ {entry.get('item_name', 'N/A')} ({entry.get('metier', 'N/A')})")
            
    except Exception as e:
        print(f"❌ Erreur : {e}")

def analyze_coefficients():
    """Analyse l'évolution des coefficients de l'IA"""
    print("\n🤖 ANALYSE DES COEFFICIENTS IA")
    print("=" * 50)
    
    try:
        if not os.path.exists("auto_formula_coefficients.json"):
            print("❌ Aucun coefficient trouvé")
            return
            
        with open("auto_formula_coefficients.json", "r", encoding="utf-8") as f:
            coeffs = json.load(f)
            
        print(f"📚 Nombre de zones : {len(coeffs)}")
        
        # Séparer les anciennes zones et les micro-zones
        old_zones = {k: v for k, v in coeffs.items() if not k.startswith('zone_') or '_' not in k[5:] or k.count('_') != 2}
        micro_zones = {k: v for k, v in coeffs.items() if k.startswith('zone_') and k.count('_') == 2 and '_' in k[5:]}
        
        print(f"   📊 Anciennes zones : {len(old_zones)}")
        print(f"   🔬 Micro-zones : {len(micro_zones)}")
        
        # Zones modifiées (différentes de la valeur par défaut)
        modified_zones = []
        for zone_name, zone_data in micro_zones.items():
            if 'progression' in zone_data:
                # Extraire le coefficient de début
                try:
                    start_coeff = int(zone_name.split('_')[1])
                    
                    # Valeur par défaut selon la plage
                    if start_coeff < 50:
                        default_prog = 0.05
                    elif start_coeff < 100:
                        default_prog = 0.1
                    elif start_coeff < 200:
                        default_prog = 0.3
                    elif start_coeff < 400:
                        default_prog = 0.6
                    elif start_coeff < 800:
                        default_prog = 1.2
                    elif start_coeff < 1500:
                        default_prog = 2.5
                    elif start_coeff < 2500:
                        default_prog = 5.0
                    else:
                        default_prog = 10.0
                    
                    current_prog = zone_data['progression']
                    if abs(current_prog - default_prog) > 0.001:  # Tolérance pour les flottants
                        modified_zones.append((zone_name, default_prog, current_prog))
                        
                except:
                    pass
        
        print(f"\n🔧 ZONES MODIFIÉES : {len(modified_zones)}")
        for zone_name, default, current in modified_zones[:10]:  # Limiter à 10
            change = ((current - default) / default) * 100
            print(f"   • {zone_name} : {default:.3f} → {current:.3f} ({change:+.1f}%)")
        
        if len(modified_zones) > 10:
            print(f"   ... et {len(modified_zones) - 10} autres zones modifiées")
            
    except Exception as e:
        print(f"❌ Erreur : {e}")

def coherence_check():
    """Vérification de cohérence globale"""
    print("\n🔍 VÉRIFICATION DE COHÉRENCE GLOBALE")
    print("=" * 50)
    
    issues = []
    
    # Vérifier que les fichiers existent
    files_to_check = [
        "bilans_sessions.json",
        "learning_data.json", 
        "auto_formula_coefficients.json",
        "simulations.json"
    ]
    
    for file in files_to_check:
        if os.path.exists(file):
            print(f"✅ {file} présent")
        else:
            print(f"❌ {file} manquant")
            issues.append(f"Fichier {file} manquant")
    
    # Vérifier la cohérence entre bilans et learning_data
    try:
        bilans_count = 0
        learning_count = 0
        
        if os.path.exists("bilans_sessions.json"):
            with open("bilans_sessions.json", "r", encoding="utf-8") as f:
                bilans = json.load(f)
                bilans_count = len(bilans)
        
        if os.path.exists("learning_data.json"):
            with open("learning_data.json", "r", encoding="utf-8") as f:
                learning = json.load(f)
                learning_count = len(learning)
        
        print(f"\n📊 Cohérence données :")
        print(f"   💾 Bilans finaux : {bilans_count}")
        print(f"   🧠 Données apprentissage : {learning_count}")
        
        if bilans_count == 0 and learning_count == 0:
            print(f"   ℹ️ Aucune donnée encore - normal pour première utilisation")
        elif abs(bilans_count - learning_count) > 1:
            issues.append(f"Incohérence entre bilans ({bilans_count}) et learning ({learning_count})")
            print(f"   ⚠️ Écart suspect entre bilans et learning data")
        else:
            print(f"   ✅ Cohérence correcte")
            
    except Exception as e:
        issues.append(f"Erreur vérification cohérence : {e}")
    
    print(f"\n🏁 RÉSUMÉ :")
    if not issues:
        print("✅ Toutes les vérifications passent - L'IA fonctionne correctement !")
    else:
        print("⚠️ Problèmes détectés :")
        for issue in issues:
            print(f"   • {issue}")

if __name__ == "__main__":
    print("🔍 MONITORING IA - FORGEMAGIE ULTIMATE")
    print("=" * 60)
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    analyze_bilans()
    analyze_learning_data()
    analyze_coefficients()
    coherence_check()
    
    print("\n" + "=" * 60)
    print("🏁 Monitoring terminé !")



