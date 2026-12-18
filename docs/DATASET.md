# Elec2 datasheet

[OpenML 151](https://www.openml.org/d/151) • [machine-readable metadata](https://www.openml.org/api/v1/json/data/151) • [ARFF file 2419](https://api.openml.org/data/v1/download/2419/electricity.arff)

Version 1 was retrieved by HTTPS on 18 December 2026. OpenML names M. Harries, J. Gama and A. Bifet, credits Gama as the source and Bifet for normalization. It lists the licence as “Public” without a specific standard licence or attribution terms. The repository downloads the source on demand. Check rights separately before redistributing the original or using it commercially. OpenML lists Harries, *Splice-2 comparative evaluation: Electricity pricing* (1999), and Gama, Medas, Castillo and Rodrigues, *Learning with drift detection* (SBIA 2004, pp. 286–295).

The market links New South Wales with Victoria. Price formation occurs more frequently than these 30-minute records. **UP and DOWN compare NSW price to a moving average over the previous 24 hours.** The metadata does not specify tie handling or exact inclusion of the current price. We preserve the published label. The system predicts the next settlement's class at the previous settlement close. It cannot answer whether the next spot price exceeds the immediately preceding one.

| Raw field | Meaning and use |
|---|---|
|date|Normalized date. Excluded from ordering and learning.|
|day|Weekday code 1–7, available from the forecast calendar.|
|period|Half-hour slot normalized from 0 to 1. Known in advance.|
|nswprice|Normalized NSW price. Only lagged differences and deviation from trailing mean.|
|nswdemand|Normalized NSW demand. Only change between prior two observations.|
|vicprice, vicdemand|Normalized Victorian price and demand. Excluded because availability is uncertain and early values repeat.|
|transfer|Scheduled interstate transfer, normalized. Omitted to keep the contract small.|
|class|Published outcome, DOWN=0, UP=1.|

## Temporal audit and EDA

The source describes 7 May 1996 through 5 December 1998. There are 45,312 rows, eight predictors and one class, no explicit missing cells, 19,237 UP and 26,075 DOWN. Every 48-slot cycle follows 0/47 through 47/47 within rounding tolerance. Weekdays advance modulo seven at all 943 boundaries. There are 944 complete cycles, one more than the inclusive stated dates. Normalized dates have five negative day transitions and one zero transition. Sorting on date would corrupt the stream. No slot gap is apparent from the calendar features, but exact dates, daylight-saving transitions and omissions of entire weeks cannot be certified. We use row order, 30 minutes per tick and 336 ticks per week.

| Zero-based rows inclusive | Purpose | DOWN | UP |
|---|---|---:|---:|
|0–47|Lag warm-up only|—|—|
|48–1343|Initial fit|745|551|
|1344–1679|Initial validation and PSI bins|232|104|
|1680–45311|Prequential evaluation|25,071|18,561|

At row t, price_gap is price[t−1] less mean price[t−48:t], excluding t. price_change and demand_change subtract value[t−2] from value[t−1]. We assume prior measurements are available even when outcome delivery is delayed. Vendor normalization and prior missing-value replacement (see ARFF relation) may encode whole-series statistics. We cannot reverse them. No additional global scaling, interpolation, random splitting or current settlement measurement enters the features. The lagged price gap is a strong persistence proxy. Test this by comparing to the last received class.

## Rebuild

Run `python -m grid.data` or initialize the environment and run `dvc repro`. The script downloads only on cache miss, validates before producing data/stream.npz and prints descriptive statistics. A checksum failure stops ingestion. Preserve the suspicious file for inspection and re-fetch the specified version separately. DVC uses a local cache and dvc.lock. No remote is necessary.

- SHA-256 `2d86fbc74c69a5c04bcde0119bce280dd6d8efa0115987edc75b77ccf024d7f2`
- OpenML MD5 `8ca97867d960ae029ae3a9ac2c923d34`

The mutation test in tests/test_grid.py modifies present and future prices and demand and requires unchanged features through the forecast row.
