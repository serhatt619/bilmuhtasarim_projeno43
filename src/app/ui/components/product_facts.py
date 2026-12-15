import flet as ft


NUTRIENTS = (
    ("energy_kcal", "Enerji", "kcal"),
    ("sugars_g", "Şekerler", "g"),
    ("carbohydrates_g", "Karbonhidrat", "g"),
    ("fat_g", "Yağ", "g"),
    ("saturated_fat_g", "Doymuş yağ", "g"),
    ("fiber_g", "Lif", "g"),
    ("protein_g", "Protein", "g"),
    ("salt_g", "Tuz", "g"),
)
EMISSIONS = (
    ("nicotine_mg", "Nikotin", "mg"),
    ("tar_mg", "Katran (zifir)", "mg"),
    ("carbon_monoxide_mg", "Karbon monoksit", "mg"),
)


def product_facts_section(product) -> list[ft.Control]:
    if "kind" not in product.keys() or product["kind"] is None:
        return []

    tobacco = product["kind"] == "tobacco"
    fields = EMISSIONS if tobacco else NUTRIENTS
    has_values = any(product[field] is not None for field, _, _ in fields)
    title = "Sigara emisyonları" if tobacco else "Besin değerleri"
    controls = [ft.Divider(), ft.Text(title, size=17, weight=ft.FontWeight.BOLD)]
    if tobacco and product["package_year"]:
        controls.append(ft.Text(f"Arşiv paketi · {product['package_year']} · Sigara başına"))
    elif not tobacco and has_values:
        controls.append(ft.Text("100 g ürün için"))

    values = []
    for field, label, unit in fields:
        number = product[field]
        if number is None and not tobacco:
            continue
        value = "Bilgi yok" if number is None else f"{number:g} {unit}".replace(".", ",")
        values.append(ft.Column([ft.Text(label), ft.Text(value, selectable=True)],
                                col={"xs": 6, "sm": 4}, spacing=3))
    if values:
        controls.append(ft.ResponsiveRow(values, run_spacing=10))
    if not has_values:
        controls.append(ft.Text("Bu ürüne ait doğrulanmış emisyon verisi bulunamadı." if tobacco
                                else "Bu ürüne ait besin verisi bulunamadı."))
    if product["source_url"]:
        controls.append(ft.TextButton("Arşiv paketi kaynağı" if tobacco else "Besin verisi kaynağı",
                                      url=product["source_url"]))
    return controls
