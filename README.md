# MatchPaw (prototype)
Sponsor-matched vet bills for the Kaggle hackathon *PetFinder.my - AI Fur Good*.

- `app/` static site; model and allocator run in the browser
- `app/photo.js` reused-photo check, plain JavaScript
- `ml/bundle.py` packs the app into one HTML file
- `docs/` cost figures, draft write-up, video script
- `notebook/matchpaw.ipynb` Kaggle notebook (edit `notebook/build.py`, then rebuild); exports `model.json` for the app
- `data/` donor-matching experiment, CC0
- `tests/simulate.js` stress test with unpredictable donors
- `tests/photo_test.js`, `tests/photo_export.py`, `tests/photo_eval.js` reused-photo check: quick test and full evaluation
- `tests/test.js` model parity, allocator optimality (vs brute force), gift edge cases

Run: `python3 -m http.server -d app 8000`. Test: `python3 tests/make_parity.py && node tests/test.js`.

Long-wait model: AUC 0.746 on unseen rescuers (95% interval 0.730 to 0.762), logistic baseline 0.684, 11,565 listings.

## Known gaps
- The matching evidence is from US donors by mail (Karlan & List 2007, doi:10.7910/DVN/27853, CC0). The 1:1 vs 3:1 difference in donor money per letter is about $0.00, 95% interval -$0.22 to +$0.21.
- In simulation, reserving the pool does not beat first come, first served when donors are scarce (`node tests/simulate.js`).
- Pets are invented and payments simulated. Gift limits run on the device; a real launch must enforce them on a server.
- Treatment price ranges are indicative, not confirmed by a clinic.
