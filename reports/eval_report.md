# Evaluation report

All labels were written by an AI assistant that also wrote the rules. They have not been verified by a human or a lawyer. The sets are small (about 20 risky sentences each), so one sentence moves recall by about 0.05. Treat the figures as indicative.

**Headline, on unseen random sentences: recall 0.55, precision 0.65, F1 0.59** (threshold 2.0).

## Summary

| Set | Used to tune current rules? | Taxonomy | Recall | Precision | F1 |
|---|---|---|---|---|---|
| Holdout (150 random) | No | v1, frozen | 0.650 | 0.351 | 0.456 |
| Holdout (150 random) | No | current | 0.550 | 0.647 | 0.595 |
| Development (150 random) | Yes | v1, frozen | 0.571 | 0.462 | 0.511 |
| Development (150 random) | Yes | current | 0.952 | 0.909 | 0.930 |
| Benchmark (40 picked) | Yes | v1, frozen | 0.400 | 0.800 | 0.533 |
| Benchmark (40 picked) | Yes | current | 1.000 | 1.000 | 1.000 |

- **Only the holdout rows estimate performance on new text.** The high development and benchmark scores come from fitting rules to those sentences; the gap between them and the holdout is the size of that overfitting.
- The benchmark is half risky, far above the rate in real documents, which also flatters its precision.
- On the holdout, v1 scores recall 0.65 and precision 0.35, against 0.55 and 0.65 for the current rules.

## Recall versus precision

A missed clause is worse for the reader than an extra one to skim, so recall is the metric to watch. A lower threshold lets single clear hints or combinations of weak ones flag a sentence. The default threshold was chosen before the holdout was scored and was not moved to suit it. The app's sensitivity control lets a reader pick another point on the holdout sweep below.

## Holdout set

### Confusion matrix (current)

| | Predicted risky | Predicted benign |
|---|---|---|
| **Labelled risky** | 11 (TP) | 9 (FN) |
| **Labelled benign** | 6 (FP) | 124 (TN) |

### By category (risky sentences only)

| Category | Sentences | Flagged | With the right category |
|---|---|---|---|
| Data sharing | 3 | 1 | 1 |
| Arbitration & disputes | 6 | 3 | 3 |
| Auto-renewal & billing | 3 | 2 | 2 |
| Liability & warranties | 8 | 5 | 5 |
| Data retention | 0 | 0 | 0 |

### Threshold sweep (current)

| Threshold | Recall | Precision | F1 | FP | FN |
|---|---|---|---|---|---|
| 1.0 | 0.900 | 0.243 | 0.383 | 56 | 2 |
| 1.5 | 0.700 | 0.359 | 0.475 | 25 | 6 |
| 2.0 | 0.550 | 0.647 | 0.595 | 6 | 9 |
| 2.5 | 0.350 | 0.583 | 0.438 | 5 | 13 |
| 3.0 | 0.350 | 0.583 | 0.438 | 5 | 13 |

### False negatives (risky, missed)

**#6 · slack_privacy** (score 1.0, labelled: data_sharing)
> For Workspaces registered to corporate entities, Slack may share Information with consent of the Workspace primary owner or authorized corporate officer, or their designee.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#30 · automattic_privacy** (score 0, labelled: data_sharing)
> For instance, we may publish aggregate statistics about the use of our Services, or share a hashed version of your email address to facilitate customized ad campaigns on other platforms.
- Matched: nothing at or above threshold
- Category scores: none

**#31 · nytimes_terms** (score 1.0, labelled: auto_renewal)
> subject to applicable law (which may include the Province of Quebec), subscriptions are renewed automatically;
- Matched: nothing at or above threshold
- Category scores: {'auto_renewal': 1.0}

**#54 · netflix_terms** (score 1.0, labelled: arbitration)
> THE ARBITRATION PROCEEDINGS IN THIS SECTION WILL BE CONDUCTED ON AN INDIVIDUAL BASIS ONLY.
- Matched: nothing at or above threshold
- Category scores: {'arbitration': 1.0}

**#81 · paypal_terms** (score 2.0, labelled: arbitration)
> The arbitrator may award on an individual basis any relief that would be available in court, including injunctive or declaratory relief only in favor of the individual party seeking relief and only to the extent necessary to provide relief warranted by that party's individual claim.
- Matched: nothing at or above threshold
- Category scores: {'arbitration': 1.0, 'liability': 1.0}

**#88 · paypal_terms** (score 2.5, labelled: liability)
> If you receive a payment for selling goods or services that is later refunded or invalidated for any reason, you are responsible for the full amount of the payment sent to you plus any fees (including any applicable chargeback fee or Dispute fee).
- Matched: nothing at or above threshold
- Category scores: {'arbitration': 1.0, 'auto_renewal': 1.5}

**#116 · discord_terms** (score 1.5, labelled: arbitration)
> The Parties clearly and unmistakably agree that the arbitrator, and not any federal, state, or local court or agency, shall have exclusive authority to resolve any question, dispute, or controversy concerning the existence, scope, validity, enforceability, or applicability of this Agreement to Arbitrate, including whether any particular claim or dispute is subject to arbitration and whether all or any part of this Agreement to Arbitrate is void or voidable.
- Matched: nothing at or above threshold
- Category scores: {'arbitration': 1.5}

**#139 · spotify_terms** (score 0, labelled: liability)
> Spotify has no obligation to provide any specific content through the Spotify Service, and Spotify or the applicable owners may remove access to particular songs, videos, podcasts, audiobooks and other Content without notice.
- Matched: nothing at or above threshold
- Category scores: none

**#141 · slack_privacy** (score 1.5, labelled: liability)
> When you click a link to a third-party site, you will be leaving our site and we don't control or endorse what is on third-party sites.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.5}

### False positives (benign, flagged)

**#1 · paypal_terms** (score 3.0, labelled: benign)
> If you have a personal account, you may cancel a recurring automatic payment 3 Business Days or more before the date of the next scheduled payment from your account settings or by contacting us through the PayPal Help Center, or by calling PayPal at (888) 221-1161.
- Matched: cancel, recurring
- Category scores: {'auto_renewal': 3.0}

**#3 · dropbox_terms** (score 4.0, labelled: benign)
> This includes disputes arising out of or relating to the interpretation or application of this "Mandatory Arbitration Provisions" section, including its scope, enforceability, revocability, or validity.
- Matched: disputes, mandatory arbitration
- Category scores: {'arbitration': 4.0}

**#4 · spotify_terms** (score 4.0, labelled: benign)
> Unless we inform you otherwise, we will allow you to retain access to the Paid Subscription for the remainder of the then-current billing period, after which we will downgrade your account to the free version of the Spotify Service.
- Matched: paid subscription, billing period
- Category scores: {'auto_renewal': 3.0, 'data_retention': 1.0}

**#89 · nytimes_terms** (score 9.5, labelled: benign)
> Under Section 5.1 (Representation and warranties; Indemnification; Limitations of Liabilities) of the Terms of Service, you do not have to indemnify and hold harmless NYTimes or any Indemnified Parties to the extent any fraud, negligence or misconduct by NYTimes or any Indemnified Party contributed to the liability and costs.
- Matched: warranties, indemnification, indemnify, hold harmless, liability
- Category scores: {'liability': 9.5}

**#114 · wikimedia_privacy** (score 2.0, labelled: benign)
> Under this Policy, we may share your information only under particular situations, which you can learn more about in the "When May We Share Your Information" section of this Privacy Policy.
- Matched: share your information
- Category scores: {'data_sharing': 2.0}

**#123 · nytimes_terms** (score 3.0, labelled: benign)
> All parts of these Terms of Sale and the Terms of Service apply to the maximum extent permitted by applicable law.
- Matched: maximum extent permitted
- Category scores: {'liability': 3.0}

## Development set (in-sample)

### Confusion matrix (current)

| | Predicted risky | Predicted benign |
|---|---|---|
| **Labelled risky** | 20 (TP) | 1 (FN) |
| **Labelled benign** | 2 (FP) | 127 (TN) |

### By category (risky sentences only)

| Category | Sentences | Flagged | With the right category |
|---|---|---|---|
| Data sharing | 4 | 4 | 4 |
| Arbitration & disputes | 2 | 2 | 1 |
| Auto-renewal & billing | 6 | 6 | 4 |
| Liability & warranties | 8 | 7 | 7 |
| Data retention | 1 | 1 | 1 |

### Threshold sweep (current)

| Threshold | Recall | Precision | F1 | FP | FN |
|---|---|---|---|---|---|
| 1.0 | 1.000 | 0.313 | 0.477 | 46 | 0 |
| 1.5 | 0.952 | 0.556 | 0.702 | 16 | 1 |
| 2.0 | 0.952 | 0.909 | 0.930 | 2 | 1 |
| 2.5 | 0.619 | 0.929 | 0.743 | 1 | 8 |
| 3.0 | 0.619 | 0.929 | 0.743 | 1 | 8 |

### False negatives (risky, missed)

**#28 · paypal_terms** (score 1.0, labelled: liability)
> If any proceeding by or against you is commenced under any provision of the United States Bankruptcy Code, as amended, or under any other bankruptcy or insolvency law, we'll be entitled to recover all reasonable costs or expenses (including reasonable legal fees and expenses) incurred in connection with the enforcement of this user agreement.
- Matched: nothing at or above threshold
- Category scores: {'auto_renewal': 1.0}

### False positives (benign, flagged)

**#12 · dropbox_terms** (score 2.0, labelled: benign)
> You hereby acknowledge that Dropbox is not a party to any agreement that you enter into as a result of the use of any document that you create or use through the Services.
- Matched: not a party to
- Category scores: {'liability': 2.0}

**#65 · nytimes_terms** (score 3.0, labelled: benign)
> We will give you reasonable notice (of at least 30 days) if we do so and provide you an opportunity to cancel or change your subscription before applying those changes to your subscription, product or service.
- Matched: cancel or change your subscription before, subscription
- Category scores: {'auto_renewal': 3.0}

## Benchmark set (in-sample)

### Confusion matrix (current)

| | Predicted risky | Predicted benign |
|---|---|---|
| **Labelled risky** | 20 (TP) | 0 (FN) |
| **Labelled benign** | 0 (FP) | 20 (TN) |

### By category (risky sentences only)

| Category | Sentences | Flagged | With the right category |
|---|---|---|---|
| Data sharing | 4 | 4 | 4 |
| Arbitration & disputes | 4 | 4 | 4 |
| Auto-renewal & billing | 4 | 4 | 4 |
| Liability & warranties | 5 | 5 | 5 |
| Data retention | 3 | 3 | 3 |

### Threshold sweep (current)

| Threshold | Recall | Precision | F1 | FP | FN |
|---|---|---|---|---|---|
| 1.0 | 1.000 | 0.769 | 0.870 | 6 | 0 |
| 1.5 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| 2.0 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| 2.5 | 0.850 | 1.000 | 0.919 | 0 | 3 |
| 3.0 | 0.850 | 1.000 | 0.919 | 0 | 3 |

### False negatives (risky, missed)

None.

### False positives (benign, flagged)

None.
