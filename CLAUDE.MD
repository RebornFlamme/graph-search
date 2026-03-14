# Schéma de la db SQLITE : 

## Format 
nom_table : 
colonne_1 colonne_2 ...

## Schema 

user : 
user_id username 

query : 
user_id query_id query parent_id root_id

query_results : 
query_id result_id rank


## Information 

parent_id : est l'id de la requête dont dépend la requête 

Exemple si une requête test qui a été faite et que l'on branch depuis un de ses résultats, le parent_id est l'id de la requete test et le root_id est l'id du résultat qui a permis de branch