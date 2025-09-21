#!/usr/bin/env python3
"""
Système d'auto-apprentissage pour la formule de Forgemagie Ultimate
Calibration automatique basée sur les tests réels d'Alain
"""

import json
import os
import math
import sys
from datetime import datetime

def _get_app_dir() -> str:
    try:
        if getattr(sys, "frozen", False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.abspath(__file__))
    except Exception:
        return os.getcwd()

class AutoLearningSystem:
    def __init__(self):
        self.coefficients_file = os.path.join(_get_app_dir(), "auto_formula_coefficients.json")
        self.learning_data_file = os.path.join(_get_app_dir(), "learning_data.json")
        self.coefficients = self.load_coefficients()
        
    def load_coefficients(self):
        """Charge les coefficients depuis le fichier JSON"""
        try:
            if os.path.exists(self.coefficients_file):
                with open(self.coefficients_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                return self._get_default_coefficients()
        except Exception as e:
            print(f"Erreur chargement coefficients: {e}")
            return self._get_default_coefficients()
    
    def save_coefficients(self):
        """Sauvegarde les coefficients dans le fichier JSON"""
        try:
            with open(self.coefficients_file, "w", encoding="utf-8") as f:
                json.dump(self.coefficients, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Erreur sauvegarde coefficients: {e}")
            return False
    
    def load_learning_data(self):
        """Charge les données d'apprentissage"""
        try:
            if os.path.exists(self.learning_data_file):
                with open(self.learning_data_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                return []
        except Exception as e:
            print(f"Erreur chargement learning data: {e}")
            return []
    
    def add_learning_data(self, data):
        """Ajoute une nouvelle donnée d'apprentissage"""
        try:
            learning_data = self.load_learning_data()
            learning_data.append(data)
            
            with open(self.learning_data_file, "w", encoding="utf-8") as f:
                json.dump(learning_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Erreur ajout learning data: {e}")
            return False
    
    def calculate_predicted_drop(self, coefficient):
        """Calcule la décroissance prédite pour un coefficient donné avec correction anti-optimiste"""
        if coefficient <= 0:
            return 0
            
        # Trouver la zone micro correspondante (tranches de 5%)
        zone_start = int(coefficient // 5) * 5
        zone_end = zone_start + 5
        zone_key = f"zone_{zone_start}_{zone_end}"
        
        # Récupérer la progression pour cette zone
        base_prediction = 0
        if zone_key in self.coefficients:
            zone_data = self.coefficients[zone_key]
            if "progression" in zone_data:
                base_prediction = zone_data["progression"]
        else:
            # Si pas de données spécifiques, utiliser les valeurs par défaut selon la plage
            base_prediction = self._get_default_progression(coefficient)
        
        # CORRECTION ANTI-OPTIMISTE - Facteur multiplicateur selon la zone
        correction_factor = self._get_optimism_correction_factor(coefficient)
        corrected_prediction = base_prediction * correction_factor
        
        return corrected_prediction
    
    def _get_optimism_correction_factor(self, coefficient):
        """Retourne un facteur de correction pour l'optimisme selon la zone"""
        if coefficient >= 500:  # Zone ultra-haute avec biais optimiste massif
            return 8.0  # Multiplier par 8 pour corriger l'optimisme
        elif coefficient >= 300:  # Zone très haute avec biais optimiste important
            return 6.0  # Multiplier par 6
        elif coefficient >= 200:  # Zone haute avec biais optimiste modéré
            return 4.0  # Multiplier par 4
        elif coefficient >= 150:  # Zone moyenne-haute avec biais optimiste léger
            return 2.5  # Multiplier par 2.5
        elif coefficient >= 100:  # Zone moyenne avec biais optimiste faible
            return 1.8  # Multiplier par 1.8
        elif coefficient >= 80:  # Zone basse-moyenne
            return 1.3  # Multiplier par 1.3
        elif coefficient >= 60:  # Zone basse
            return 1.1  # Multiplier par 1.1
        else:  # Zone très basse
            return 1.0  # Pas de correction
    
    def _get_default_progression(self, coefficient):
        """Retourne la progression par défaut selon la plage de coefficient"""
        if coefficient < 50:
            return 0.05
        elif coefficient < 100:
            return 0.1
        elif coefficient < 200:
            return 0.3
        elif coefficient < 400:
            return 0.6
        elif coefficient < 800:
            return 1.2
        elif coefficient < 1500:
            return 2.5
        elif coefficient < 2500:
            return 5.0
        else:
            return 10.0
    
    def _get_default_coefficients(self):
        """Génère les coefficients par défaut"""
        coefficients = {}
        
        # Zones principales avec valeurs par défaut
        zones = [
            (0, 50, 0.05),      # Très bas coefficients
            (50, 100, 0.1),     # Bas coefficients  
            (100, 200, 0.3),    # Moyens coefficients
            (200, 400, 0.6),    # Hauts coefficients
            (400, 800, 1.2),    # Très hauts coefficients
            (800, 1500, 2.5),   # Extrêmes
            (1500, 2500, 5.0),  # Mega extrêmes
            (2500, 4000, 10.0)  # Ultra extrêmes
        ]
        
        for start, end, prog in zones:
            for i in range(start, end, 5):
                zone_key = f"zone_{i}_{i+5}"
                coefficients[zone_key] = {"progression": prog}
        
        return coefficients
    
    def adapt_formula_from_bilan(self, bilan_data):
        """Adapte la formule basée sur les données réelles du bilan"""
        try:
            coeff_initial = bilan_data.get('coeff_initial', 0)
            coeff_final = bilan_data.get('coeff_final', 0)
            nb_objets = bilan_data.get('nb_objets', 1)
            
            if coeff_initial <= 0 or nb_objets <= 0:
                return {"status": "error", "message": "Données invalides"}
            
            # Calculer la décroissance réelle observée
            decroissance_reelle = (coeff_initial - coeff_final) / nb_objets
            
            # Calculer ce que notre formule actuelle prédit
            decroissance_predite = self.calculate_predicted_drop(coeff_initial)
            
            # Calculer l'erreur relative
            if decroissance_predite > 0:
                erreur_relative = abs(decroissance_predite - decroissance_reelle) / decroissance_predite * 100
            else:
                erreur_relative = 999.9  # Erreur maximale si prédiction nulle
            
            # Calculer la confiance (inversement proportionnelle à l'erreur)
            confiance = max(0, 100 - erreur_relative)
            
            zones_modifiees = 0
            
            # Si l'erreur est significative (>10%), adapter la formule
            if erreur_relative > 10:
                zones_modifiees = self._adapt_micro_zones(coeff_initial, coeff_final, nb_objets, decroissance_reelle)
            
            return {
                "status": "success",
                "erreur_relative": erreur_relative,
                "confiance": confiance,
                "zones_modifiees": zones_modifiees,
                "decroissance_reelle": decroissance_reelle,
                "decroissance_predite": decroissance_predite
            }
            
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def _adapt_micro_zones(self, coeff_initial, coeff_final, nb_objets, decroissance_reelle):
        """Adapte les micro-zones basées sur les données réelles avec algorithme amélioré"""
        zones_modifiees = 0
        
        # Calculer l'erreur pour ajuster le poids d'adaptation
        decroissance_predite = self.calculate_predicted_drop(coeff_initial)
        erreur_relative = abs(decroissance_predite - decroissance_reelle) / max(decroissance_reelle, 0.1)
        
        # CORRECTION DU BIAIS OPTIMISTE - Poids d'adaptation renforcés
        is_critical_zone = 60 <= coeff_initial <= 100  # Zone critique souvent sous-estimée
        is_high_zone = coeff_initial >= 200  # Zone haute avec biais optimiste massif
        is_medium_zone = 100 <= coeff_initial < 200  # Zone moyenne avec biais optimiste modéré
        
        # Détection du biais optimiste (prédiction < réalité)
        is_optimistic_bias = decroissance_predite < decroissance_reelle
        
        # Poids d'adaptation renforcés pour corriger l'optimisme
        if is_high_zone and is_optimistic_bias:  # Zone haute + optimisme = correction massive
            poids_principal = 0.9  # Adaptation ultra-agressive
            poids_adjacent = 0.7
        elif is_medium_zone and is_optimistic_bias:  # Zone moyenne + optimisme = correction forte
            poids_principal = 0.8  # Adaptation très agressive
            poids_adjacent = 0.6
        elif is_critical_zone and is_optimistic_bias:  # Zone critique + optimisme = correction agressive
            poids_principal = 0.8  # Adaptation très agressive
            poids_adjacent = 0.6
        elif erreur_relative > 5.0:  # Erreur très importante
            poids_principal = 0.7
            poids_adjacent = 0.5
        elif erreur_relative > 2.0:  # Erreur importante
            poids_principal = 0.6
            poids_adjacent = 0.4
        elif erreur_relative > 1.0:  # Erreur modérée
            poids_principal = 0.5
            poids_adjacent = 0.3
        else:  # Erreur faible
            poids_principal = 0.3  # Adaptation douce
            poids_adjacent = 0.2
        
        # Adapter la zone principale (celle du coefficient initial)
        zone_start = int(coeff_initial // 5) * 5
        zone_end = zone_start + 5
        zone_key = f"zone_{zone_start}_{zone_end}"
        
        if zone_key not in self.coefficients:
            self.coefficients[zone_key] = {}
        
        # Mise à jour pondérée intelligente
        if "progression" in self.coefficients[zone_key]:
            ancien_prog = self.coefficients[zone_key]["progression"]
            nouveau_prog = ancien_prog * (1 - poids_principal) + decroissance_reelle * poids_principal
        else:
            nouveau_prog = decroissance_reelle
        
        self.coefficients[zone_key]["progression"] = nouveau_prog
        zones_modifiees += 1
        
        # Adapter les zones adjacentes avec propagation intelligente
        for offset in [-5, 5]:
            adj_start = zone_start + offset
            if adj_start >= 0:
                adj_end = adj_start + 5
                adj_key = f"zone_{adj_start}_{adj_end}"
                
                if adj_key not in self.coefficients:
                    self.coefficients[adj_key] = {}
                
                # Facteur de distance pour la propagation
                facteur_distance = 0.6  # Réduction pour zone adjacente
                
                if "progression" in self.coefficients[adj_key]:
                    ancien_prog = self.coefficients[adj_key]["progression"]
                    nouveau_prog = ancien_prog * (1 - poids_adjacent) + (decroissance_reelle * facteur_distance) * poids_adjacent
                else:
                    nouveau_prog = decroissance_reelle * facteur_distance
                
                self.coefficients[adj_key]["progression"] = nouveau_prog
                zones_modifiees += 1
        
        # Adapter aussi les zones dans la trajectoire du brisage
        trajectoire_zones = self._get_trajectory_zones(coeff_initial, coeff_final, nb_objets)
        for traj_zone in trajectoire_zones:
            if traj_zone not in self.coefficients:
                self.coefficients[traj_zone] = {}
            
            # Adaptation plus faible pour les zones de trajectoire
            poids_trajectoire = poids_principal * 0.3
            
            if "progression" in self.coefficients[traj_zone]:
                ancien_prog = self.coefficients[traj_zone]["progression"]
                nouveau_prog = ancien_prog * (1 - poids_trajectoire) + decroissance_reelle * poids_trajectoire
            else:
                nouveau_prog = decroissance_reelle * 0.7
            
            self.coefficients[traj_zone]["progression"] = nouveau_prog
            zones_modifiees += 1
        
        # Sauvegarder les modifications
        self.save_coefficients()
        
        return zones_modifiees
    
    def _get_trajectory_zones(self, coeff_initial, coeff_final, nb_objets):
        """Calcule les zones traversées pendant le brisage"""
        zones = set()
        
        # Simuler la trajectoire
        coeff_actuel = coeff_initial
        decroissance_moyenne = (coeff_initial - coeff_final) / nb_objets
        
        for i in range(nb_objets):
            zone_start = int(coeff_actuel // 5) * 5
            zone_end = zone_start + 5
            zone_key = f"zone_{zone_start}_{zone_end}"
            zones.add(zone_key)
            coeff_actuel -= decroissance_moyenne
        
        return zones
    
    def auto_calibrate(self, learning_data):
        """Auto-calibration basée sur une nouvelle donnée d'apprentissage"""
        try:
            # Ajouter aux données d'apprentissage
            self.add_learning_data(learning_data)
            
            # Extraire les paramètres
            coeff_depart = learning_data.get("coeff_depart", 0)
            taux_final = learning_data.get("taux_final_reel", 0)
            nb_objets = learning_data.get("nb_objets_finaux", 1)
            
            if coeff_depart <= 0 or nb_objets <= 0:
                return {"status": "error", "message": "Données invalides"}
            
            # Calculer la décroissance observée
            decroissance_observee = (coeff_depart - taux_final) / nb_objets
            
            # Adapter la formule
            adaptation_result = self.adapt_formula_from_bilan({
                "coeff_initial": coeff_depart,
                "coeff_final": taux_final,
                "nb_objets": nb_objets
            })
            
            return {
                "status": "success",
                "decroissance_observee": decroissance_observee,
                "adaptation": adaptation_result,
                "total_data": len(self.load_learning_data())
            }
            
        except Exception as e:
            return {"status": "error", "message": str(e)}

# Instance globale pour l'utilisation dans l'application
auto_learning = AutoLearningSystem()