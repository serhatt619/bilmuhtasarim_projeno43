CREATE TABLE product_facts (
    product_id INTEGER PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('nutrition', 'tobacco')),
    energy_kcal REAL CHECK (energy_kcal >= 0),
    fat_g REAL CHECK (fat_g >= 0),
    saturated_fat_g REAL CHECK (saturated_fat_g >= 0),
    carbohydrates_g REAL CHECK (carbohydrates_g >= 0),
    sugars_g REAL CHECK (sugars_g >= 0),
    fiber_g REAL CHECK (fiber_g >= 0),
    protein_g REAL CHECK (protein_g >= 0),
    salt_g REAL CHECK (salt_g >= 0),
    nicotine_mg REAL CHECK (nicotine_mg >= 0),
    tar_mg REAL CHECK (tar_mg >= 0),
    carbon_monoxide_mg REAL CHECK (carbon_monoxide_mg >= 0),
    package_year INTEGER CHECK (package_year BETWEEN 1900 AND 2100),
    source_url TEXT
);
