from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from scraper import scrape_allrecipes

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect('menu_planner.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    conn = get_db_connection()
    recipes = conn.execute('SELECT * FROM recipes').fetchall()
    conn.close()
    return render_template('index.html', recipes=recipes)

@app.route('/scrape', methods=('GET', 'POST'))
def scrape():
    if request.method == 'POST':
        url = request.form['url']
        scraped_data = scrape_allrecipes(url)
        if scraped_data:
            scraped_data['url'] = url
            return render_template('add_recipe.html', recipe=scraped_data)
        else:
            return "Failed to scrape recipe.", 400
    return render_template('scrape.html')

@app.route('/add', methods=('GET', 'POST'))
def add():
    if request.method == 'POST':
        name = request.form['name']
        url = request.form['url']
        instructions = request.form['instructions']

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO recipes (name, url, instructions) VALUES (?, ?, ?)',
                       (name, url, instructions))
        recipe_id = cursor.lastrowid

        ingredient_names = request.form.getlist('ingredient_name[]')
        quantities = request.form.getlist('quantity[]')
        preparation_notes = request.form.getlist('preparation_notes[]')

        for i in range(len(ingredient_names)):
            ingredient_name = ingredient_names[i]
            if ingredient_name:
                cursor.execute('INSERT OR IGNORE INTO ingredients (name) VALUES (?)', (ingredient_name,))
                ingredient = cursor.execute('SELECT id FROM ingredients WHERE name = ?', (ingredient_name,)).fetchone()
                ingredient_id = ingredient['id']
                cursor.execute('INSERT INTO recipe_ingredients (recipe_id, ingredient_id, quantity, preparation_notes) VALUES (?, ?, ?, ?)',
                               (recipe_id, ingredient_id, quantities[i], preparation_notes[i]))

        conn.commit()
        conn.close()
        return redirect(url_for('index'))

    return render_template('add_recipe.html', recipe=None)

@app.route('/edit/<int:id>', methods=('GET', 'POST'))
def edit(id):
    conn = get_db_connection()
    recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (id,)).fetchone()
    ingredients = conn.execute('''
        SELECT i.name, ri.quantity, ri.preparation_notes
        FROM ingredients i
        JOIN recipe_ingredients ri ON i.id = ri.ingredient_id
        WHERE ri.recipe_id = ?
    ''', (id,)).fetchall()

    if request.method == 'POST':
        name = request.form['name']
        url = request.form['url']
        instructions = request.form['instructions']

        cursor = conn.cursor()
        cursor.execute('UPDATE recipes SET name = ?, url = ?, instructions = ? WHERE id = ?',
                       (name, url, instructions, id))

        cursor.execute('DELETE FROM recipe_ingredients WHERE recipe_id = ?', (id,))

        ingredient_names = request.form.getlist('ingredient_name[]')
        quantities = request.form.getlist('quantity[]')
        preparation_notes = request.form.getlist('preparation_notes[]')

        for i in range(len(ingredient_names)):
            ingredient_name = ingredient_names[i]
            if ingredient_name:
                cursor.execute('INSERT OR IGNORE INTO ingredients (name) VALUES (?)', (ingredient_name,))
                ingredient = cursor.execute('SELECT id FROM ingredients WHERE name = ?', (ingredient_name,)).fetchone()
                ingredient_id = ingredient['id']
                cursor.execute('INSERT INTO recipe_ingredients (recipe_id, ingredient_id, quantity, preparation_notes) VALUES (?, ?, ?, ?)',
                               (id, ingredient_id, quantities[i], preparation_notes[i]))

        conn.commit()
        conn.close()
        return redirect(url_for('index'))

    conn.close()
    return render_template('edit_recipe.html', recipe=recipe, ingredients=ingredients)

@app.route('/delete/<int:id>')
def delete(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM recipe_ingredients WHERE recipe_id = ?', (id,))
    conn.execute('DELETE FROM recipes WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/recipe/<int:id>')
def recipe(id):
    conn = get_db_connection()
    recipe = conn.execute('SELECT * FROM recipes WHERE id = ?', (id,)).fetchone()
    ingredients = conn.execute('''
        SELECT i.name, ri.quantity, ri.preparation_notes
        FROM ingredients i
        JOIN recipe_ingredients ri ON i.id = ri.ingredient_id
        WHERE ri.recipe_id = ?
    ''', (id,)).fetchall()
    conn.close()
    return render_template('recipe.html', recipe=recipe, ingredients=ingredients)

if __name__ == '__main__':
    app.run(debug=True)
