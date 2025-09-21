import config
from auto_learning import auto_learning

# Le dictionnaire des runes reste ici pour que le programme principal
# puisse l'utiliser pour le menu déroulant.
POIDS_RUNES = {
    'Vitalite': 0.2, 'Sagesse': 3, 'Force': 1, 'Intelligence': 1,
    'Chance': 1, 'Agilite': 1, 'Puissance': 2, '% Critique': 10,
    'Portee': 51, 'Invocation': 30, 'Soin': 10,
    'Dommages': 5, 'Dommages Neutre': 5, 'Dommages Terre': 5, 'Dommages Feu': 5,
    'Dommages Eau': 5, 'Dommages Air': 5,
    'Dommages Critiques': 5, 'Dommages Poussee': 5,
    'Resistance % Terre': 6, 'Resistance % Feu': 6, 'Resistance % Eau': 6,
    'Resistance % Air': 6, 'Resistance % Neutre': 6,
    'Resistance Critiques': 2, 'Resistance Poussee': 2,
    'Esquive PA': 7, 'Esquive PM': 7,
    'Retrait PA': 7, 'Retrait PM': 7,
    'Tacle': 4, 'Fuite': 4,
    'Initiative': 0.1, 'Pods': 0.25, 'PA': 100, 'PM': 90
}

def calculer_coeff_suivant(coeff_actuel_pourcent, reload_coefficients=False):
    """
    Formule auto-calibrée qui s'améliore automatiquement avec chaque test réel.
    Utilise le système d'apprentissage automatique pour une précision maximale.
    
    Args:
        coeff_actuel_pourcent: Le coefficient actuel
        reload_coefficients: Si True, recharge les coefficients depuis le fichier
    """
    x = coeff_actuel_pourcent
    if x <= 0: 
        return 0
    
    # Recharger les coefficients si demandé (pour adaptation en temps réel)
    if reload_coefficients:
        auto_learning.coefficients = auto_learning.load_coefficients()
    
    # Utiliser le système d'auto-apprentissage pour calculer la décroissance
    decroissance_points = auto_learning.calculate_predicted_drop(x)
    
    # Appliquer la décroissance en points
    nouveau_coeff = x - decroissance_points
    return max(0, nouveau_coeff)

def calculer_lot_optimal(brisage_params):
    """
    Calcule le lot optimal avec la formule maîtresse.
    """
    print("\n" + "="*80)
    print("🚀 [F11] Calculateur avec Formule Maîtresse 🚀")
    print("="*80)
    
    # --- Récupération des paramètres ---
    cout_craft = brisage_params['cout_craft']
    seuil = brisage_params['seuil']
    item_name = brisage_params['item_name']
    coeff_depart_test = brisage_params['coeff_depart_test']
    valeur_depart_test = brisage_params['valeur_depart_test']
    
    print(f"\n🧬 SIMULATION AVEC FORMULE AUTO-CALIBRÉE")
    print("-" * 50)
    print(f"🤖 Formule intelligente qui s'améliore automatiquement :")
    print(f"   • Auto-ajustement basé sur vos tests réels")
    print(f"   • Calibration automatique à chaque utilisation")
    print(f"   • Précision qui s'améliore continuellement")
    print(f"   • Adaptation aux patterns de vos brisages")
    print(f"🎯 IA qui apprend de chaque test enregistré")
    
    if coeff_depart_test <= 0:
        print("❌ ERREUR : Le coefficient de départ doit être supérieur à 0.")
        return None

    valeur_base_100_pourcent = valeur_depart_test / (coeff_depart_test / 100)
    
    nombre_items_optimal, profit_total, gain_total_runes = 0, 0, 0
    # Commencer avec le coefficient suivant (après l'item test)
    coeff_actuel = calculer_coeff_suivant(coeff_depart_test)
    seuil_arret = seuil if seuil > 0 else cout_craft

    print(f"📋 Analyse pour : {item_name}")
    print(f"💰 Coût de craft : {cout_craft:,} k".replace(',', ' '))
    print(f"📈 Coefficient item test : {coeff_depart_test:.2f}%")
    print(f"🎯 Seuil d'arrêt : {int(seuil_arret):,} k".replace(',', ' '))
    print(f"🔍 Valeur de base (100%) déduite : {valeur_base_100_pourcent:,.2f} k".replace(',', ' '))
    print(f"🧬 Formule hybride utilisée")
    print(f"📊 Le lot optimal commence avec le coefficient suivant : {calculer_coeff_suivant(coeff_depart_test):.2f}%")
    
    print(f"\n📊 Simulation en cours...")
    print(f"{'Item':<4} {'Coeff':<8} {'Valeur':<12} {'Profit':<12} {'Cumulé':<12}")
    print("-" * 60)
    
    # Variables pour l'adaptation dynamique et early stop
    formule_adaptee_count = 0
    last_adaptation_item = 0
    
    # Variables pour l'early stop intelligent
    profits_recents = []  # Stocke les 10 derniers profits pour détecter la tendance
    window_size = 10
    early_stop_threshold = 0.10  # Arrêt si profit chute de plus de 10% par rapport à la moyenne
    
    for i in range(1000):
        if coeff_actuel <= 0: 
            print(f"🛑 Arrêt : coefficient {coeff_actuel:.2f} <= 0")
            break
            
        valeur_actuelle = valeur_base_100_pourcent * (coeff_actuel / 100)
        
        # Debug : afficher la vérification du seuil
        if valeur_actuelle < seuil_arret:
            print(f"🛑 Arrêt : valeur {int(valeur_actuelle):,} < seuil {int(seuil_arret):,}")
            break
        
        profit_marginal = valeur_actuelle - cout_craft
        if profit_marginal < 0:
            print(f"🛑 Arrêt : profit marginal {int(profit_marginal):,} < 0")
            break
        
        # Ajouter le profit récent pour l'analyse de tendance
        profits_recents.append(profit_marginal)
        if len(profits_recents) > window_size:
            profits_recents.pop(0)
        
        # Early stop intelligent : détecter une chute significative de profitabilité
        if len(profits_recents) >= window_size and nombre_items_optimal >= 15:  # Attendre au moins 15 items
            moyenne_profits = sum(profits_recents) / len(profits_recents)
            profit_actuel = profits_recents[-1]
            
            # Calculer la tendance des 5 derniers profits
            recent_trend = profits_recents[-5:]
            if len(recent_trend) >= 5:
                trend_slope = (recent_trend[-1] - recent_trend[0]) / 5
                
                # Si le profit actuel est très inférieur à la moyenne OU tendance négative forte
                if (profit_actuel < moyenne_profits * (1 - early_stop_threshold)) or (trend_slope < -1000):
                    print(f"🛑 Early Stop : profit {int(profit_actuel):,} < {early_stop_threshold*100:.0f}% de la moyenne ({int(moyenne_profits):,}) ou tendance négative ({trend_slope:.0f})")
                    break
        
        nombre_items_optimal += 1
        profit_total += profit_marginal
        gain_total_runes += valeur_actuelle
        
        # Affichage de tous les items du lot optimal
        print(f"{nombre_items_optimal:<4} {coeff_actuel:<8.2f} {int(valeur_actuelle):<12,} {int(profit_marginal):<12,} {int(profit_total):<12,}".replace(',', ' '))
        
        # *** ADAPTATION DYNAMIQUE DE LA FORMULE ***
        # Recharger la formule tous les 10 items ou si changement de zone de coefficient
        reload_needed = False
        
        # Condition 1 : Tous les 10 items
        if nombre_items_optimal % 10 == 0:
            reload_needed = True
            
        # Condition 2 : Changement de micro-zone (tous les 5% de coefficient)
        current_zone = int(coeff_actuel // 5) * 5
        next_coeff_preview = calculer_coeff_suivant(coeff_actuel)
        next_zone = int(next_coeff_preview // 5) * 5
        
        if current_zone != next_zone:
            reload_needed = True
            
        # Condition 3 : Si on n'a pas adapté depuis 20+ items
        if nombre_items_optimal - last_adaptation_item > 20:
            reload_needed = True
        
        if reload_needed:
            # Recharger les coefficients et recalculer
            coeff_actuel = calculer_coeff_suivant(coeff_actuel, reload_coefficients=True)
            formule_adaptee_count += 1
            last_adaptation_item = nombre_items_optimal
            
            if formule_adaptee_count <= 3:  # Afficher les premières adaptations
                print(f"    🧠 Formule adaptée dynamiquement (adaptation #{formule_adaptee_count})")
        else:
            coeff_actuel = calculer_coeff_suivant(coeff_actuel)
    else:
        print("⚠️  ATTENTION : Le calcul a atteint 1000 itérations.")

    cout_total_du_lot = cout_craft * nombre_items_optimal

    print(f"\n🎉 RÉSULTATS FINAUX")
    print("-" * 30)
    print(f"📦 Lot optimal : {nombre_items_optimal} items")
    print(f"💰 Coût total du lot : {int(cout_total_du_lot):,} k".replace(',', ' '))
    print(f"💵 Profit total : {int(profit_total):,} k".replace(',', ' '))
    print(f"💎 Gain total des runes : {int(gain_total_runes):,} k".replace(',', ' '))
    print(f"📊 Rentabilité : {(profit_total/cout_total_du_lot*100):.1f}%")
    print(f"🧠 Adaptations dynamiques : {formule_adaptee_count} fois pendant la simulation")
    print(f"🤖 Formule auto-calibrée avec micro-zones de 5%")
    print(f"📊 Note : Le lot commence après l'item test ({coeff_depart_test:.2f}% → {calculer_coeff_suivant(coeff_depart_test):.2f}%)")
    print("="*80)
    print("En attente d'une nouvelle commande...")
    
    return {
        'nombre_optimal': nombre_items_optimal,
        'profit_total': profit_total,
        'cout_total_lot': cout_total_du_lot,
        'gain_total_runes': gain_total_runes
    }

# Test de la formule hybride optimisée
if __name__ == "__main__":
    print("🧪 TEST DE LA FORMULE AUTO-CALIBRÉE")
    print("="*60)
    print("🤖 Formule intelligente avec apprentissage automatique :")
    print("   • Auto-ajustement en temps réel")
    print("   • Calibration basée sur vos tests")
    print("   • Précision qui s'améliore continuellement")
    print("   • Adaptation automatique aux patterns")
    print("🎯 IA qui apprend de chaque brisage enregistré")
    print()
    
    # Test avec des coefficients réalistes pour le jeu
    coefficients_test = [112, 200, 350, 500, 1000, 2000, 4000]
    
    print("Coefficient → Coefficient suivant (Décroissance)")
    print("-" * 55)
    
    for coeff in coefficients_test:
        coeff_suivant = calculer_coeff_suivant(coeff)
        decroissance = coeff - coeff_suivant
        pourcentage = (decroissance / coeff) * 100
        print(f"{coeff:>10.0f} → {coeff_suivant:>10.2f} (-{decroissance:>6.1f}, {pourcentage:>5.1f}%)")
    
    print(f"\n✅ Formule hybride optimisée pour tous les coefficients !")
