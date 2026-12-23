# MatchPaw: pay half a vet bill, a local business pays the rest
*Draft for the Kaggle Writeup. Add the live demo, video and notebook links before submitting.*

## The problem
"Donate Now" asks people to give to a general need. Rescuers face something more specific: a vet bill with an amount and an invoice. MatchPaw turns each bill into a target a donor can see finished.

## How it works
A local business, such as a pet shop or clinic, funds a match pool. A rescuer posts a bill. MatchPaw reserves the pool for bills it can complete, favouring pets likely to wait longest for a home. Every donor ringgit on those bills is matched 1:1 until the bill is paid.

**What the sponsor gets:** its name on every matched bill, a hard spending limit, and a report of the bills it helped finish.

**Who pays:** donors and sponsor businesses. **Where money goes:** to the clinic that issued the invoice, never to the person who posted it. In this prototype all pets, sponsors and payments are simulated.

## Model 1: who waits longest?
We predict whether a listing is still not adopted after 100 days, using 11,565 single-pet listings from PetFinder.my's Adoption Prediction data. We use 12 inputs a rescuer can type into a form.

| Check | Model | AUC |
|---|---|---|
| Rescuers never seen in training | Gradient boosting | **0.746** (95% interval 0.730 to 0.762) |
| Rescuers never seen in training | Logistic regression | 0.684 |
| Random split | Gradient boosting | 0.770 |

The random split looks better because the same rescuer's listings fall on both sides. We report the stricter figure. [Replace this section with the upgraded model's results once the new notebook has run.] [Add the calibration and "where it goes wrong" findings from the notebook.]

## Evidence 2: how large should the match be?
We re-analysed a randomised experiment by Karlan and List (2007), in which 50,083 past donors received a plain letter or a 1:1, 2:1 or 3:1 match offer.

- Any match offer raised the share who gave from 1.79% to 2.20%.
- 3:1 showed no clear gain in donor money over 1:1: about $0.00 per letter, 95% interval -$0.22 to +$0.21.
- A 3:1 sponsor pays three times as much for each donor dollar.

So MatchPaw uses 1:1. These were US donors reached by post, and a modest gain from larger matches cannot be ruled out. Matching may not be the best offer either: in a German field experiment, announcing a large lead gift worked better (Huck and Rasul, 2011). A Malaysian pilot should test both.

**Who to ask first.** On the same data, a model scored on donors it had not seen ranks who gives with AUC 0.717. Asking the likeliest 20% reaches 50% of givers and 44% of the money. We also tried to predict who responds to the match itself; that failed on held-out donors, so everyone gets the same offer.

## Splitting the pool
Spreading a pool evenly can leave every bill unfinished. We choose the set of bills with the greatest total urgency that the pool can complete, using an exact knapsack solver in the browser. It matched brute force in all 400 random tests.

We then stress-tested it with simulated, unpredictable donors: 20 bills, a RM 1,000 pool and 200 runs per scenario. "Urgency finished" adds up the long-wait risk of pets whose bills were completed. Here half of visitors pick from the top three cards:

| Visits | First come, oldest on top | First come, urgent on top | MatchPaw without the model | MatchPaw |
|---|---|---|---|---|
| 2,000 | 0.70 | **1.80** | 1.57 | 1.77 |
| 6,000 | 2.37 | 4.15 | 4.01 | **4.48** |
| 14,000 | 4.13 | 5.61 | 5.64 | **5.88** |

Showing urgent, nearly finished bills first brings most of the benefit. Reserving the pool adds a further 5% to 8% once traffic is moderate, but nothing when donors are scarce. The model adds 4% to 13%. An alternative that focused the match on three bills did worse overall, so we dropped it. These are invented scenarios, not forecasts. Run `node tests/simulate.js` to reproduce them, including the case where nobody follows the card order.

## Safeguards
- One donor can draw at most RM 200 of match a day and give five times a minute.
- A bill is held for a person to check if the clinic is not confirmed, the invoice is missing or reused, the price is unusual, the rescuer has three open bills, or **the photo has been used before**.
- Held bills get no match and cannot receive gifts. A flag never rejects a bill by itself.

**Reused-photo check.** A plain JavaScript check (2.7 KB, no neural network) looks for matching details that moved together. We tried it on 20 breeds, fixed the cutoff, then scored it once on 500 real photos from 17 other breeds (Oxford-IIIT Pet): 250 stored, 250 not.

| Edit (simulated) | Reused photos found | New photos wrongly held | AUC |
|---|---|---|---|
| Light crop | 100% | 2.8% | 1.000 |
| Medium crop, recolour | 100% | 1.6% | 0.999 |
| Heavy crop, low quality | 98.8% | 1.6% | 0.999 |
| Rotated, caption, sticker | 99.6% | 2.4% | 0.999 |

Half the photos in each crop test were also mirrored at random. About half of the wrong holds (11 of 21) came from three pairs showing what looks like the same animal in the same scene; we still count them as errors. This is separate from the waiting-time model's score. The edits are simulated, not real fraud, and wrong holds will rise as more photos are stored, so a large launch needs a stricter cutoff or a first-stage filter.

In this demo the limits, photo index and reviewer desk live on one device. A real launch must run them on a server with verified accounts.

## Running cost
Scoring and photo checks run on the visitor's device. Under stated assumptions, 1,000 monthly users would leave RM 159 to RM 754 for vet bills after fees and a RM 40 server. Only the download size is measured. See `docs/costs.md`, or change the assumptions in the app.

## Limitations
- The wait data is historical, and the model shows association, not cause.
- Wait risk is not medical urgency. A clinic should be able to override the order.
- Sponsor matching is not a new idea, and other entries use it. Our contribution is choosing whole bills to finish, testing that choice against unpredictable donors, and reporting where it does not help.
- We have not tested the app with real donors, rescuers or sponsors.

## Next step
A pilot with one clinic, one sponsor and about 20 real bills, comparing matched with unmatched bills.
