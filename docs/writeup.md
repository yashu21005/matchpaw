# MatchPaw: pay half a vet bill, a local business pays the rest
*Draft for the Kaggle Writeup. Add the live demo, video and notebook links before submitting.*

## The problem
"Donate Now" asks people to give to a general need. Rescuers face something more specific: a vet bill with an amount and an invoice. MatchPaw turns each bill into a target a donor can see finished.

## How it works
A local business, such as a pet shop or clinic, funds a match pool. A rescuer posts a bill. MatchPaw reserves the pool for bills it can complete, favouring pets likely to wait longest for a home. Every donor ringgit on those bills is matched 1:1 until the bill is paid.

**Who pays:** donors and sponsor businesses. **Where money goes:** to the clinic that issued the invoice, never to the person who posted it. In this prototype all pets, sponsors and payments are simulated.

## Model 1: who waits longest?
We predict whether a listing is still not adopted after 100 days, using 11,565 single-pet listings from PetFinder.my's Adoption Prediction data. We use 12 inputs a rescuer can type into a form.

| Check | Model | AUC |
|---|---|---|
| Rescuers never seen in training | Gradient boosting | **0.746** (95% interval 0.730 to 0.762) |
| Rescuers never seen in training | Logistic regression | 0.684 |
| Random split | Gradient boosting | 0.770 |

The random split looks better because the same rescuer's listings fall on both sides. We report the stricter figure. [Add the calibration and "where it goes wrong" findings from the notebook.]

## Evidence 2: how large should the match be?
We re-analysed a randomised experiment by Karlan and List (2007), in which 50,083 past donors received a plain letter or a 1:1, 2:1 or 3:1 match offer.

- Any match offer raised the share who gave from 1.79% to 2.20%.
- 3:1 showed no clear gain in donor money over 1:1: about $0.00 per letter, 95% interval -$0.22 to +$0.21.
- A 3:1 sponsor pays three times as much for each donor dollar.

So MatchPaw uses 1:1. These were US donors reached by post, and a modest gain from larger matches cannot be ruled out. A Malaysian pilot should A/B test it.

## Splitting the pool
Spreading a pool evenly can leave every bill unfinished. We choose the set of bills with the greatest total urgency that the pool can complete, using an exact knapsack solver in the browser. It matched brute force in all 400 random tests. It assumes donors will cover their half, which only a pilot can confirm.

## Safeguards
- One donor can draw at most RM 200 of match a day and give five times a minute.
- A bill is held for a person to check if its invoice was already used or is missing, its price is unusual, or the rescuer already has three open bills.
- Held bills get no match and cannot receive gifts.

The demo applies these limits on the device, so a real launch must enforce them on a server with verified accounts. The price ranges are placeholders until a partner clinic supplies real ones.

## Running cost
The app is 21.4 KB compressed and scoring costs nothing. Under stated assumptions, 1,000 monthly users would fund RM 200 to RM 800 of vet bills, against RM 45 to RM 60 in server costs and payment fees. Only the download size is measured. The full table is in `docs/costs.md`.

## Limitations
- The wait data is historical, and the model shows association, not cause.
- Wait risk is not medical urgency. A clinic should be able to override the order.
- We have not tested the app with real donors, rescuers or sponsors.

## Next step
A pilot with one clinic, one sponsor and about 20 real bills, comparing matched with unmatched bills.
