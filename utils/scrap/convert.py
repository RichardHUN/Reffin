import json
import os

def generate_seed_script():
    input_file = 'leagues_by_country.json'
    output_file = 'init-tags.sql'

    # 1. Read the JSON file
    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found.")
        return

    with open(input_file, 'r', encoding='utf-8') as file:
        data = json.load(file)

    # Initialize the SQL query with the table creation
    sql_query = """CREATE TABLE IF NOT EXISTS tags (
    id SERIAL PRIMARY KEY,
    country_name VARCHAR(255) NOT NULL,
    league_name VARCHAR(255) NOT NULL,
    UNIQUE(country_name, league_name)
);\n\n"""

    sql_query += "INSERT INTO tags (country_name, league_name) VALUES\n"
    
    values = []
    
    # 2. Flatten the data
    for country, leagues in data.items():
        for league in leagues:
            # Escape single quotes in names (e.g., "Côte d'Ivoire" -> "Côte d''Ivoire")
            safe_country = country.replace("'", "''")
            safe_league = league.replace("'", "''")
            values.append(f"('{safe_country}', '{safe_league}')")

    # 3. Join the values and add the conflict resolution clause
    sql_query += ",\n".join(values)
    sql_query += "\nON CONFLICT (country_name, league_name) DO NOTHING;\n"

    # 4. Write to the .sql file
    with open(output_file, 'w', encoding='utf-8') as file:
        file.write(sql_query)
        
    print(f"SQL seed file generated successfully as {output_file}!")

if __name__ == "__main__":
    generate_seed_script()