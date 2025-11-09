import requests
from bs4 import BeautifulSoup
import re

def parse_ingredient(ingredient_text):
    # This is a simple regex, it can be improved for more complex cases
    match = re.match(r'(\d+(?:/\d+)?(?:\s+\d+/\d+)?)\s*(\w+\b)?\s*(.*)', ingredient_text)
    if match:
        quantity = match.group(1).strip()
        unit = match.group(2).strip() if match.group(2) else ''
        name = match.group(3).strip()
        return {'quantity': quantity, 'unit': unit, 'name': name}
    else:
        return {'quantity': '', 'unit': '', 'name': ingredient_text}

def scrape_allrecipes(url):
    try:
        response = requests.get(url)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching URL: {e}")
        return None

    soup = BeautifulSoup(response.content, 'html.parser')

    recipe = {}

    name_element = soup.find('h1')
    recipe['name'] = name_element.get_text(strip=True) if name_element else 'No name found'

    ingredients = []
    ingredient_elements = soup.select('.mntl-structured-ingredients__list-item')
    for item in ingredient_elements:
        quantity_el = item.find('span', {'data-ingredient-quantity': 'true'})
        unit_el = item.find('span', {'data-ingredient-unit': 'true'})
        name_el = item.find('span', {'data-ingredient-name': 'true'})

        if name_el:
            quantity = quantity_el.text.strip() if quantity_el else ''
            unit = unit_el.text.strip() if unit_el else ''
            name = name_el.text.strip()
            ingredients.append({'quantity': quantity, 'name': name, 'unit': unit})

    recipe['ingredients'] = ingredients

    instructions = []
    instruction_elements = soup.select('.mntl-sc-block-group--LI')
    for step in instruction_elements:
        instructions.append(step.get_text(strip=True))

    recipe['instructions'] = "\n".join(instructions)

    return recipe

if __name__ == '__main__':
    test_url = 'https://www.allrecipes.com/recipe/23600/worlds-best-lasagna/'
    scraped_data = scrape_allrecipes(test_url)
    if scraped_data:
        print(f"Name: {scraped_data['name']}")
        print("\nIngredients:")
        for ing in scraped_data['ingredients']:
            print(f"- {ing['quantity']} {ing['unit']} {ing['name']}")
        print("\nInstructions:")
        print(scraped_data['instructions'])
