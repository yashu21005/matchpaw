# MatchPaw (prototype)
Sponsor-matched vet bills for the Kaggle hackathon *PetFinder.my - AI Fur Good*.

- `app/` static site; model and allocator run in the browser
- `ml/train_wait.py` trains the long-wait model
- `notebook/matchpaw.ipynb` Kaggle notebook (edit `notebook/build.py`, then rebuild); exports `model.json` for the app
- `data/` donor-matching experiment, CC0
- `tests/test.js` model parity, allocator optimality (vs brute force), gift edge cases

Run: `python3 -m http.server -d app 8000`. Test: `node tests/test.js`.

## Known gaps
- Trained on TensorFlow's public `petfinder-mini`, which has no rescuer ID. The AUC may be optimistic; retrain on the Kaggle data with splits grouped by rescuer.
- The matching evidence is from US donors by mail (Karlan & List 2007, doi:10.7910/DVN/27853, CC0). The 1:1 vs 3:1 difference in donor money per letter is about $0.00, 95% interval -$0.22 to +$0.21.
- The allocator maximises urgency of bills it *could* finish. It does not yet model whether donors turn up.
- Pets are invented and payments simulated. No bot protection or bill verification yet.
