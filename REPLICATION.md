# Replicating the common-path tests

Version 1.0, 17 December 2026. Run the commands from the root of an unpacked release or the fixed Git tag. Use a new destination for each rebuild, with Python assertions enabled. The source files and the paper are UTF-8. [REPRODUCED.txt](REPRODUCED.txt) records the two runs for this version.

## Check the results without a network connection

With CPython 3.12, no third-party Python packages are needed for the core check.

```sh
python -B -S code/rebuild.py ../audit
```

The new directory starts with code, identifiers, the return extract, calendar, input manifest and witness files. It receives no precomputed exhibits. The check reconstructs 405 panels, verifies the proposed certificates and recomputes the tables, plot, cost tests and explorer data. A second program reads the extract by share class and checks the return alignment and cost calculations independently using decimal arithmetic. Finally, all 14 result files are compared byte for byte with the release. Look for `All exhibits match byte for byte.` An exception or a nonzero exit code is a failure. A Python environment with no custom site hooks is recommended as subprocesses inherit that environment.

For just the two calculation steps, with no final byte comparison, run

```sh
python -B -S code/results.py ../out
python -B -S code/crosscheck.py ../out
```

## Rebuild from the external data and repeat the witness search

In a clean Python environment install the packages listed in [requirements.txt](requirements.txt). Set the environment variable `OPENBLAS_NUM_THREADS` to `1` for the numerical search. The reference run used the Windows x64 builds with CPython 3.12.14.

```sh
python -m pip install -r requirements.txt
python -B code/download.py ../raw
python -B code/extract.py ../raw
python -B code/rebuild.py ../fresh --raw ../raw --refit
```

The downloader checks every byte count and SHA-256 against [the manifest](data/manifest.json). It retrieves 84 Parquet files totaling 82,665,023 bytes, or checks an existing cache. Extraction needs DuckDB 1.4.4. The standalone extraction compares the result with [filings.csv](data/filings.csv). The last command repeats extraction and uses NumPy 2.3.5 to search for the witnesses. Omit `--refit` to check the bundled witnesses on newly extracted data. Omit `--raw ../raw` to search using the bundled extract. Different floating point environments may return different witnesses. The program prints their filenames when this happens. Searches merely propose certificates. The proof checks accept them only after the relevant inequalities, signs and interval conditions have been verified. Compare the exhibits even when a search appears successful.

## Provenance and sample

- The [SEC Form N-PORT data sets](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets) provide structured public filings. See Part B, item 5.a of Form N-PORT and the [SEC data guide](https://www.sec.gov/files/nport_readme.pdf) for monthly total returns.
- Our inputs are the CC0 Parquet conversion at [trader298/sec-nport, revision a9ace4083d364415e6e558c3514d9e6aa3519519](https://huggingface.co/datasets/trader298/sec-nport/tree/a9ace4083d364415e6e558c3514d9e6aa3519519). The three tables cover 28 filing quarters, 2019 Q4 through 2026 Q3. We match the submission, fund and return tables by accession and check each class against [funds.csv](data/funds.csv). This reproduces the pinned structured records. We have not checked every field against original XML.
- Each of 675 dated NPORT-P records contributes three consecutive percentage returns ending in its report month. Gross wealth is one plus the percentage divided by 100. Series and share-class identifiers define the 25 funds. The sample is balanced from September 2019 to May 2026. The final three months were processed as a separate extension using data already public at the time of the study.
- Session counts are in [sessions.csv](data/sessions.csv). For optional checks, obtain the [French daily factors ZIP](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip) and the historical NAV file from [ProShares](https://www.proshares.com/resources/data-downloads). Leave the files outside the project. These downloads can change. They are excluded from the release and the estimates.

```sh
python -B -S code/calendar_audit.py ../FF_Daily.zip
python -B -S code/nav_audit.py ../historical_nav.csv
```

The calendar comparison uses dates alone. The NAV calculation omits distributions. A discrepancy with the filing return can arise even when both values are accurate.

## Reading the exhibits

In [panels.csv](results/panels.csv) a row is an index-month. DJ, MC, ND, RU and SP denote the Dow Jones Industrial Average, S&P MidCap 400, Nasdaq-100, Russell 2000 and S&P 500. The suffixes m3, m2, m1, p2 and p3 denote the respective targets −3, −2, −1, +2 and +3.

- `gross` gives the five input wealth relatives. Most paired `lo` and `hi` fields are outward bounds in multiplicative basis points, 10,000 times the smallest worst-case factor minus 10,000. Zero on both sides records exact compatibility for the relevant model in these data. A row with a positive lower endpoint exhibits a strict discrepancy.
- `hull` and `quad` refer to concave and concave quadratic log wealth. `month` fixes the number of shocks at the session count. `all` takes the infimum over positive finite counts. `penalty` encloses the difference between those two minima on the multiplicative basis point scale. `spread` gives a different quantity in annual log basis points on a 365-day basis.
- `omit` repeats the test at the session count after deleting one target. All factors are required to remain positive on the original leverage interval, even when an endpoint is omitted. The [offline explorer](index.html) reads [panels.js](results/panels.js), a view of this table.
- `minimum` is the smallest exact reset count. It is blank when no finite count fits. The `previous` interval concerns the count just below this minimum. The rounding fields concern the minimum over observations perturbed within ±0.000000005 in gross units, as detailed in the paper. The `blocks` column lists shock multiplicities in a finite certificate, and `blocking_subset` lists the selected leverage sites. The five `err` fields give signed log residuals at the witness in basis points, observed relative to fitted.
- [charges.csv](results/charges.csv) covers two annualization clocks, calendar days divided by 365 or sessions divided by 252. The dispersion caps and `bound_bp` are annual log basis points. Positive `bound_bp` entries certify strict lower bounds. A zero gives no positive bound. The two indicated months generate the pairwise restriction. For each cap, `empty` counts individually excluded months, `miss` is the lower bound on exclusions under a fixed vector of charges and `yearly` allows a separate vector each calendar year. Columns beginning with `nonquarter` and `since2021` give sample restrictions for the 100-point cap. Bounds use necessary conditions and may understate exclusions.

## Build the article

From the release root or either complete rebuild directory, run the following command three times with XeLaTeX, Times New Roman and TeX Gyre Termes Math available. The reference run used TeX Live 2024. Software versions, font installations and PDF metadata may change the binary file.

```sh
xelatex -no-shell-escape -halt-on-error paper.tex
```

The verification record covers the numerical certificates conditional on the paper's mathematical results and observations. It does not classify the cause of a fund deviation.
