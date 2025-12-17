"""Plotting referendum results in pandas.

In short, we want to make beautiful map to report results of a referendum. In
some way, we would like to depict results with something similar to the maps
that you can find here:
https://github.com/x-datascience-datacamp/datacamp-assignment-pandas/blob/main/example_map.png

To do that, you will load the data as pandas.DataFrame, merge the info and
aggregate them by regions and finally plot them on a map using `geopandas`.
"""
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt


def load_data():
    """Load data from the CSV files referundum/regions/departments."""
    referendum = pd.read_csv("data/referendum.csv", sep=';')
    regions = pd.read_csv("data/regions.csv")
    departments = pd.read_csv("data/departments.csv")

    return referendum, regions, departments


referendum, regions, departments = load_data()


def merge_regions_and_departments(regions, departments):
    """Merge regions and departments in one DataFrame.

    The columns in the final DataFrame should be:
    ['code_reg', 'name_reg', 'code_dep', 'name_dep']
    """
    regions.rename(columns={'code': 'code_reg', 'name': 'name_reg'},
                   inplace=True)
    departments.rename(columns={'region_code': 'code_reg',
                                'code': 'code_dep',
                                'name': 'name_dep'}, inplace=True)
    regions_and_departments = regions.merge(departments, on='code_reg')
    return regions_and_departments[['code_reg', 'name_reg', 'code_dep',
                                    'name_dep']]


def _normalize_dep_code(s: pd.Series) -> pd.Series:
    s = s.astype(str).str.strip().str.upper()
    # zfill apenas para códigos puramente numéricos com 1 ou 2 dígitos
    mask_1or2_digits = s.str.fullmatch(r"\d{1,2}", na=False)
    s.loc[mask_1or2_digits] = s.loc[mask_1or2_digits].str.zfill(2)
    return s


def merge_referendum_and_areas(referendum, regions_and_departments):
    """Merge referendum and regions_and_departments in one DataFrame.

    Drop lines relative to DOM-TOM-COM departments and french living abroad,
    which all have a code that contains `Z`.
    """
    ref = referendum.copy()
    rad = regions_and_departments.copy()

    # cria colunas esperadas pelo teste sem destruir as originais
    ref["code_dep"] = _normalize_dep_code(ref["Department code"])
    ref["name_dep"] = ref["Department name"]

    rad["code_dep"] = _normalize_dep_code(rad["code_dep"])

    # remove códigos com Z nos dois lados (DOM/TOM/COM + estrangeiro)
    ref = ref[~ref["code_dep"].str.contains("Z", na=False)]
    rad = rad[~rad["code_dep"].str.contains("Z", na=False)]

    # evita name_dep_x / name_dep_y: mantém name_dep do referendo e remove do
    # rad
    rad = rad.drop(columns=["name_dep"])

    out = ref.merge(rad, on="code_dep", how="inner")

    # garante que não tem NaN (o teste pede isso)
    out = out.dropna()

    return out


def compute_referendum_result_by_regions(referendum_and_areas):
    """Return a table with the absolute count for each region.

    The return DataFrame should be indexed by `code_reg` and have columns:
    ['name_reg', 'Registered', 'Abstentions', 'Null', 'Choice A', 'Choice B']
    """
    cols_counts = ['Registered', 'Abstentions', 'Null', 'Choice A', 'Choice B']

    out = (
        referendum_and_areas
        .groupby('code_reg', dropna=False)
        .agg({'name_reg': 'first', **{c: 'sum' for c in cols_counts}})
    )
    return out[['name_reg'] + cols_counts]


def plot_referendum_map(referendum_result_by_regions):
    """Plot a map with the results from the referendum.

    * Load the geographic data with geopandas from `regions.geojson`.
    * Merge these info into `referendum_result_by_regions`.
    * Use the method `GeoDataFrame.plot` to display the result map. The results
      should display the rate of 'Choice A' over all expressed ballots.
    * Return a gpd.GeoDataFrame with a column 'ratio' containing the results.
    """
    regions_geojson = gpd.read_file('data/regions.geojson')
    regions_geojson.rename(columns={'code': 'code_reg'}, inplace=True)
    referendum_result_by_regions = referendum_result_by_regions.merge(
        regions_geojson, on='code_reg', how='left')
    referendum_result_by_regions['ratio'] = (
        referendum_result_by_regions['Choice A'] /
        (referendum_result_by_regions['Registered'] -
         referendum_result_by_regions['Abstentions'] -
         referendum_result_by_regions['Null'])
        )
    referendum_result_by_regions = referendum_result_by_regions[
        ['code_reg', 'name_reg', 'ratio', 'geometry']]
    referendum_result_by_regions = gpd.GeoDataFrame(
        referendum_result_by_regions)
    referendum_result_by_regions.plot('ratio', legend=True, vmin=0,
                                      vmax=1, cmap='RdBu')
    return referendum_result_by_regions


if __name__ == "__main__":

    referendum, df_reg, df_dep = load_data()
    regions_and_departments = merge_regions_and_departments(
        df_reg, df_dep
    )
    referendum_and_areas = merge_referendum_and_areas(
        referendum, regions_and_departments
    )
    referendum_results = compute_referendum_result_by_regions(
        referendum_and_areas
    )
    print(referendum_results)

    plot_referendum_map(referendum_results)
    plt.show()
