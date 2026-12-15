# Evaluation report

All labels were written by an AI assistant that also wrote the rules. They have not been verified by a human or a lawyer. Both sets are small, so treat the figures as indicative.

Threshold: **2.0**.

## Summary

| Set | Taxonomy | Recall | Precision | F1 |
|---|---|---|---|---|
| Holdout (150 random) | v1, frozen | 0.524 | 0.423 | 0.468 |
| Holdout (150 random) | v2, current | 0.524 | 0.423 | 0.468 |
| Benchmark (40 picked) | v1, frozen | 0.400 | 0.800 | 0.533 |
| Benchmark (40 picked) | v2, current | 1.000 | 0.909 | 0.952 |

**Read the holdout v2 row as the estimate of real performance.** v2 was tuned by looking at the benchmark errors, so its benchmark score is in-sample and optimistic. The holdout was drawn and labelled after v2 was fixed, and nothing was changed afterwards. The benchmark is also half risky, far above the rate in real documents, which flatters precision.

## Recall versus precision

Recall is the priority: a missed clause is worse for the reader than an extra one to skim. A lower threshold lets combinations of weak hints flag a sentence, which raises recall and costs precision. A higher one requires a high-signal phrase or a clear one. The sweeps below show the effect.

## Holdout set

### Confusion matrix (v2)

| | Predicted risky | Predicted benign |
|---|---|---|
| **Labelled risky** | 11 (TP) | 10 (FN) |
| **Labelled benign** | 15 (FP) | 114 (TN) |

### By category (risky sentences only)

| Category | Sentences | Flagged | With the right category |
|---|---|---|---|
| Data sharing | 4 | 0 | 0 |
| Arbitration & disputes | 2 | 2 | 1 |
| Auto-renewal & billing | 6 | 5 | 3 |
| Liability & warranties | 8 | 3 | 3 |
| Data retention | 1 | 1 | 1 |

### Threshold sweep (v2)

| Threshold | Recall | Precision | F1 | FP | FN |
|---|---|---|---|---|---|
| 1.0 | 0.810 | 0.270 | 0.405 | 46 | 4 |
| 1.5 | 0.524 | 0.355 | 0.423 | 20 | 10 |
| 2.0 | 0.524 | 0.423 | 0.468 | 15 | 10 |
| 2.5 | 0.429 | 0.429 | 0.429 | 12 | 12 |
| 3.0 | 0.429 | 0.429 | 0.429 | 12 | 12 |

### False negatives (risky, missed)

**#7 · spotify_terms** (score 0, labelled: liability)
> WHILE USING THE SPOTIFY SERVICE, YOU MAY HAVE ACCESS TO EXPLICIT CONTENT FILTERING FEATURES, BUT USE OF THESE FEATURES MAY STILL RESULT IN SOME EXPLICIT CONTENT BEING SERVED AND YOU SHOULD NOT RELY ON SUCH FEATURES TO FILTER ALL EXPLICIT CONTENT.
- Matched: nothing at or above threshold
- Category scores: none

**#28 · paypal_terms** (score 1.0, labelled: liability)
> If any proceeding by or against you is commenced under any provision of the United States Bankruptcy Code, as amended, or under any other bankruptcy or insolvency law, we'll be entitled to recover all reasonable costs or expenses (including reasonable legal fees and expenses) incurred in connection with the enforcement of this user agreement.
- Matched: nothing at or above threshold
- Category scores: {'auto_renewal': 1.0}

**#54 · nytimes_terms** (score 2.0, labelled: liability)
> We are not providing any representations, warranties or undertaking any contractual covenants on the quality of service provided by any Third Party Payment Provider to you.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0, 'liability': 1.0}

**#60 · zoom_terms** (score 1.0, labelled: data_sharing)
> You are solely responsible for your and your End Users' compliance with all Laws that apply to your and your End Users' access to and use of the Services and Software, including Laws requiring you to provide proper End User notifications and to obtain proper End User consents, which may be necessary to allow Zoom and Zoom's authorized third parties to access, use, and share Customer Content.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#64 · wikimedia_privacy** (score 0, labelled: liability)
> Unfortunately, there is no such thing as completely secure data transmission or storage, so we cannot guarantee that our security will not be breached (by technical measures or through violation of our policies and procedures).
- Matched: nothing at or above threshold
- Category scores: none

**#75 · automattic_privacy** (score 0, labelled: data_sharing)
> Automattic uses cookies and other technologies like pixel tags to help us identify and track visitors, usage, and access preferences for our Services, as well as track and understand email campaign effectiveness and to deliver targeted ads.
- Matched: nothing at or above threshold
- Category scores: none

**#86 · zoom_terms** (score 1.0, labelled: liability)
> Zoom does not guarantee the interoperation, integration, or support of any Third-Party Offerings.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#107 · automattic_privacy** (score 1.0, labelled: data_sharing)
> Subsidiaries and independent contractors: We may disclose information about you to our subsidiaries and independent contractors who need the information to help us provide our Services or process the information on our behalf.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#122 · github_privacy** (score 1.0, labelled: data_sharing)
> We disclosed the following categories of personal information for a business purpose in the last 12 months: identifiers/contact information, demographic information (such as gender and rough geographic location), payment information, commercial information, Internet or other electronic network activity information, geolocation data, audio, electronic, visual or similar information, and inferences drawn from the above.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#123 · nytimes_terms** (score 0, labelled: auto_renewal)
> Unless expressly specified otherwise in these Terms of Sale, all charges are nonrefundable.
- Matched: nothing at or above threshold
- Category scores: none

### False positives (benign, flagged)

**#3 · zoom_terms** (score 3.0, labelled: benign)
> If the Dispute is not resolved within sixty (60) calendar days of when either you or Zoom submitted a Pre-Arbitration Demand, an arbitration can be brought.
- Matched: dispute, arbitration
- Category scores: {'arbitration': 3.0}

**#8 · zoom_terms** (score 3.0, labelled: benign)
> Each Order Form will specify your Initial Subscription Term and any applicable Renewal Term for the Services.
- Matched: initial subscription term, renewal
- Category scores: {'auto_renewal': 3.0}

**#20 · netflix_terms** (score 3.0, labelled: benign)
> The arbitrator has the authority to grant motions dispositive of all or part of any claim or Dispute and is encouraged to resolve matters as efficiently as possible under the circumstances of the Dispute.
- Matched: arbitrator, dispute
- Category scores: {'arbitration': 3.0}

**#23 · paypal_terms** (score 2.0, labelled: benign)
> The arbitrator is authorized to impose any sanctions available under Federal Rule of Civil Procedure 11 and the JAMS Rules on represented parties and their counsel.
- Matched: arbitrator
- Category scores: {'arbitration': 2.0}

**#57 · spotify_terms** (score 2.0, labelled: benign)
> The arbitrator may consider rulings in other arbitrations involving different users, but an arbitrator's ruling will not be binding or have preclusive effect in any proceeding involving different users.
- Matched: arbitrator
- Category scores: {'arbitration': 2.0}

**#65 · nytimes_terms** (score 3.0, labelled: benign)
> We will give you reasonable notice (of at least 30 days) if we do so and provide you an opportunity to cancel or change your subscription before applying those changes to your subscription, product or service.
- Matched: cancel or change your subscription before, subscription
- Category scores: {'auto_renewal': 3.0}

**#68 · zoom_terms** (score 3.0, labelled: benign)
> If you have a Dispute with Zoom, prior to initiating arbitration, you agree to mail an individualized request ("Pre-Arbitration Demand") to ATTN: Litigation Department, Zoom Communications, Inc., 55 Almaden Blvd., San Jose, CA 95113 so that we can work together to resolve the Dispute.
- Matched: dispute, arbitration
- Category scores: {'arbitration': 3.0}

**#71 · spotify_terms** (score 3.5, labelled: benign)
> But if a court of competent jurisdiction decides that the staging process set forth in this "Mass arbitration" section applies to your Dispute and is not enforceable (and after exhaustion of all appeals), then your Dispute will proceed in a court of competent jurisdiction, consistent with the remainder of the Terms, and will not proceed in arbitration.
- Matched: court of competent, arbitration, dispute
- Category scores: {'arbitration': 3.5}

**#81 · netflix_terms** (score 3.0, labelled: benign)
> Any arguments that one or more of the waivers described in this section are void, voidable, unconscionable, or otherwise unenforceable as written must be resolved by a court of competent jurisdiction, not by an arbitrator.
- Matched: court of competent, arbitrator
- Category scores: {'arbitration': 3.0}

**#99 · discord_terms** (score 6.5, labelled: benign)
> The Parties also agree that a good-faith challenge by either Party to the fees imposed by an arbitration provider does not constitute a default, waiver, or breach of this Section while such challenge remains pending before the arbitration provider, the arbitrator, and/or a court of competent jurisdiction and all due dates for those fees shall be tolled during the pendency of such challenge.
- Matched: arbitration, arbitration provider, arbitrator, court of competent
- Category scores: {'arbitration': 5.5, 'auto_renewal': 1.0}

**#108 · dropbox_terms** (score 4.5, labelled: benign)
> For all other claims, the costs and fees of arbitration shall be allocated in accordance with the arbitration provider's rules, including rules regarding frivolous or improper claims.
- Matched: claims, arbitration, arbitration provider
- Category scores: {'arbitration': 3.5, 'auto_renewal': 1.0}

**#126 · zoom_terms** (score 2.0, labelled: benign)
> Any arbitration award may be enforced (such as through a judgment) in any court with jurisdiction.
- Matched: arbitration
- Category scores: {'arbitration': 2.0}

**#131 · github_privacy** (score 3.0, labelled: benign)
> We do not "sell" or "share" the personal information of known minors under 16 years of age.
- Matched: sell" or "share" the personal information
- Category scores: {'data_sharing': 3.0}

**#133 · zoom_terms** (score 4.0, labelled: benign)
> The parties shall work in good faith with the arbitrator to complete each Bellwether Arbitration within one hundred and twenty (120) calendar days of its initial pre-hearing conference.
- Matched: arbitrator, arbitration
- Category scores: {'arbitration': 4.0}

**#145 · paypal_terms** (score 3.0, labelled: benign)
> You can choose to opt-out of the Arbitration Agreement by following the Opt-Out Procedure and sending us a written notice postmarked no later than 30 days after the date you accept the user agreement for the first time.
- Matched: arbitration agreement
- Category scores: {'arbitration': 3.0}

## Benchmark set (in-sample for v2)

### Confusion matrix (v2)

| | Predicted risky | Predicted benign |
|---|---|---|
| **Labelled risky** | 20 (TP) | 0 (FN) |
| **Labelled benign** | 2 (FP) | 18 (TN) |

### By category (risky sentences only)

| Category | Sentences | Flagged | With the right category |
|---|---|---|---|
| Data sharing | 4 | 4 | 4 |
| Arbitration & disputes | 4 | 4 | 4 |
| Auto-renewal & billing | 4 | 4 | 4 |
| Liability & warranties | 5 | 5 | 5 |
| Data retention | 3 | 3 | 3 |

### Threshold sweep (v2)

| Threshold | Recall | Precision | F1 | FP | FN |
|---|---|---|---|---|---|
| 1.0 | 1.000 | 0.769 | 0.870 | 6 | 0 |
| 1.5 | 1.000 | 0.909 | 0.952 | 2 | 0 |
| 2.0 | 1.000 | 0.909 | 0.952 | 2 | 0 |
| 2.5 | 0.850 | 0.944 | 0.895 | 1 | 3 |
| 3.0 | 0.850 | 0.944 | 0.895 | 1 | 3 |

### False negatives (risky, missed)

None.

### False positives (benign, flagged)

**#24 · netflix_terms** (score 3.0, labelled: benign)
> If you opt out of this Arbitration Agreement, all other parts of the Terms of Use will continue to apply to you.
- Matched: arbitration agreement
- Category scores: {'arbitration': 3.0}

**#25 · zoom_terms** (score 2.0, labelled: benign)
> If you have a gross monthly income of less than 300% of the federal poverty guidelines, you may be entitled to a waiver of certain arbitration costs.
- Matched: arbitration
- Category scores: {'arbitration': 2.0}
