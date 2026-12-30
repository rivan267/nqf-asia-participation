# Data and code for "Does the framework bind?"

This repository holds the data and scripts behind the following article:

> Sutrisno, Maisyaroh, Mustiningsih, and Raden Bambang Sumarsono. "Does the framework bind? National qualifications reform and post-compulsory participation in sixteen Asian systems, 2000–2024." Accepted for publication in *Research in Post-Compulsory Education*.

We match the year in which Asian systems adopted a national qualifications framework to World Bank series on participation, and compare each system with itself before and after adoption.

## Contents

| Path | What it holds |
|---|---|
| `data/adoption/nqf_adoption.csv` | Adoption year, instrument and later revision for seventeen systems, coded by the authors |
| `data/adoption/provenance.tsv` | Where the adoption dates come from and when they were read |
| `data/raw/worldbank_2026-11/` | World Bank API responses for the outcomes, as downloaded in November 2026 |
| `data/raw/worldbank_2026-12/` | World Bank API responses for population, secondary enrolment and labour market conditions, as downloaded in December 2026 |
| `data/derived/country_year.csv` | One row per system and year, built from the November files |
| `scripts/` | The scripts listed below |
| `output/` | Everything the scripts produce |
| `SHA256SUMS.txt` | Checksums of all files in `data/` |
| `CITATION.cff` | How to cite the article and this repository |

Each `provenance.tsv` in the World Bank folders gives the exact request address and the retrieval time.

## Running the analysis

Python 3 with the packages in `requirements.txt` is enough. From the repository root:

    pip install -r requirements.txt
    sh run_all.sh

The run takes a few seconds and needs no internet connection.

| Script | Produces | Used in the article |
|---|---|---|
| `build_panel.py` | `data/derived/country_year.csv` | Section 4.1 |
| `analysis.py` | `output/analysis.txt` | Sections 5.2 to 5.6 |
| `robustness_checks.py` | `output/robustness_checks.txt` | Section 5.6 |
| `tables.py` | `output/tables/` | Tables 2 to 5 |
| `figures.py` | `output/figures/` | Figures 1 to 3 |

Table 1 sets out the four claims in words and has no calculation behind it. In the published Table 2, the entries for China's regional frameworks and Japan's 2025 endorsement come from UNESCO, Cedefop and ETF (2026), *Global Inventory of Regional and National Qualifications Frameworks 2025*, vol. 2, https://doi.org/10.2801/8224881. They play no part in the calculations.

## Variables

`nqf_adoption.csv`

| Column | Meaning |
|---|---|
| `iso3`, `country` | System code and name |
| `framework` | Name of the framework |
| `adoption_year` | Year of legal adoption; empty where there is none or the source gives no year |
| `legal_instrument` | Instrument or approving body, where the source names one |
| `later_revision` | Later change to the framework or its legal basis |
| `status` | `adopted`; `partial` (sectoral framework, Mongolia); `none`, `exploring` or `developing` (no national framework in the period); `unknown_year` (Sri Lanka, left out of the main analysis) |
| `source_note` | What the UNESCO-UNEVOC country profile says, in short |

World Bank indicators

| Code | Series | Column in `country_year.csv` |
|---|---|---|
| SE.SEC.ENRL.VO.ZS | Vocational share of secondary enrolment (%) | `voc_share_sec` |
| SE.SEC.ENRL.VO | Vocational pupils in secondary education | `voc_pupils` |
| SE.SEC.ENRL.VO.FE.ZS | Share of women in vocational secondary enrolment (%) | `voc_female_share` |
| SE.TER.ENRR | Gross tertiary enrolment ratio (%) | `tertiary_gross` |
| SL.UEM.NEET.ZS | Young people not in education, employment or training (%) | `youth_neet` |
| SL.UEM.1524.ZS | Youth unemployment (%) | read directly by `analysis.py` |
| SL.EMP.1524.SP.ZS | Share of young people in work (%) | read directly by `analysis.py` |
| SL.TLF.ACTI.1524.ZS | Youth labour force participation (%) | read directly by `analysis.py` |
| NY.GDP.MKTP.KD.ZG | GDP growth (%) | read directly by `analysis.py` |
| SP.POP.TOTL | Population | read directly by `analysis.py` |
| SE.SEC.ENRL | Pupils in secondary education | read directly by `analysis.py` |

No missing year was filled in. The World Bank revises its series, so a new download may differ from the files kept here.

## Sources and licences

- World Bank series: World Bank Open Data, https://data.worldbank.org, licensed under CC BY 4.0. The World Bank compiles them from the UNESCO Institute for Statistics, the International Labour Organization, the United Nations Population Division and national accounts.
- Adoption dates: coded by the authors from the UNESCO-UNEVOC TVET country profiles. The separate UNESCO-UNEVOC list of frameworks is not copied here, because UNESCO's terms of use do not allow its databases to be redistributed. `data/adoption/provenance.tsv` gives its address, the retrieval date and a checksum. The two dates we take from it are written in `scripts/robustness_checks.py`.
- Our own data files, tables and figures: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/.
- Scripts: MIT licence, see `LICENSE`.

## Contact

Sutrisno (corresponding author), Department of Educational Administration, Faculty of Education, Universitas Negeri Malang, Indonesia
