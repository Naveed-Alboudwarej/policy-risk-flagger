# Evaluation report

Labels were not assigned or reviewed by a human or a lawyer, and were produced by the same process that wrote the rules. Treat the figures as indicative.

**Headline, the last untouched measurement (v4 rules): recall 0.58 (95% interval 0.46-0.70), precision 0.64 (0.50-0.75), F1 0.61** at threshold 2.0. The recall target of 0.80 is **not met**.

Leaving out sentences marked ambiguous: recall 0.70, precision 0.65 (361 sentences).

The current rules (v5) score recall 0.58 and precision 0.65 on the same sentences. **That is not an untouched result:** v5 was written after the errors on this set had been read. Measuring v5 properly needs a new test set.

## Before and after tuning

| Set | Used to tune current rules? | Rules | Recall | Precision | F1 |
|---|---|---|---|---|---|
| Test (400 random, documents never tuned on) | No | v1, first rules | 0.417 | 0.543 | 0.472 |
| Test (400 random, documents never tuned on) | No | v3, before concept frames | 0.450 | 0.771 | 0.568 |
| Test (400 random, documents never tuned on) | No | v4, before negation handling | 0.583 | 0.636 | 0.609 |
| Test (400 random, documents never tuned on) | No | v5, current | 0.583 | 0.648 | 0.614 |
| Former holdout (150 random) | Yes | v1, first rules | 0.650 | 0.351 | 0.456 |
| Former holdout (150 random) | Yes | v3, before concept frames | 0.550 | 0.647 | 0.595 |
| Former holdout (150 random) | Yes | v4, before negation handling | 0.900 | 0.720 | 0.800 |
| Former holdout (150 random) | Yes | v5, current | 0.900 | 0.720 | 0.800 |
| Development (150 random) | Yes | v1, first rules | 0.571 | 0.462 | 0.511 |
| Development (150 random) | Yes | v3, before concept frames | 0.952 | 0.909 | 0.930 |
| Development (150 random) | Yes | v4, before negation handling | 1.000 | 0.656 | 0.792 |
| Development (150 random) | Yes | v5, current | 1.000 | 0.656 | 0.792 |
| Benchmark (40 picked) | Yes | v1, first rules | 0.400 | 0.800 | 0.533 |
| Benchmark (40 picked) | Yes | v3, before concept frames | 1.000 | 1.000 | 1.000 |
| Benchmark (40 picked) | Yes | v4, before negation handling | 1.000 | 1.000 | 1.000 |
| Benchmark (40 picked) | Yes | v5, current | 1.000 | 1.000 | 1.000 |

- **Only the v1, v3 and v4 test rows were measured on unseen text.** The current test row is close to it but not untouched, and the other sets were used to fit rules.
- The benchmark is half risky, far above the rate in real documents, which flatters its precision.

## Operating threshold

The operating threshold is 2.0. It was chosen on the development sets before the test set was scored and was not moved afterwards. The app's threshold control gives access to the other rows below.

## Changes after the test set was scored

After v4 was scored: "passed to" is read as data sharing and a provider paying filing fees is no longer a cost to the user (neither changed any figure); then v5 replaced the sentence-wide negation discount with clause-level handling of negation, opt-outs, protective lead-ins and exceptions. v5 was designed on hand-written sentences and the three tuning sets. One fix followed its test run, from a hand-written sentence: "nothing limits our right to ..." no longer counts as a protection for the user.

## Label audit

The 150 former holdout sentences were re-checked before the latest tuning, without looking at predictions. No label was changed, so scores on that set were the same before and after the audit. Ambiguous items and sentence fragments are flagged in `data/holdout_sentences.json`; ambiguous test sentences are flagged in `data/test_sentences.json`.

## Test set (current rules, not untouched)

### Confusion matrix (current)

| | Predicted risky | Predicted benign |
|---|---|---|
| **Labelled risky** | 35 (TP) | 25 (FN) |
| **Labelled benign** | 19 (FP) | 321 (TN) |

### Recall by category

| Category | Sentences | Flagged by v4 | Flagged by current | Current recall | With the right category |
|---|---|---|---|---|---|
| Data sharing | 19 | 8 | 8 | 0.42 | 8 |
| Arbitration & disputes | 8 | 6 | 6 | 0.75 | 6 |
| Auto-renewal & billing | 4 | 3 | 3 | 0.75 | 3 |
| Liability & warranties | 19 | 14 | 14 | 0.74 | 14 |
| Data retention | 10 | 4 | 4 | 0.40 | 4 |

### Thresholds, before and after tuning

| Threshold | v4 recall | v4 precision | Current recall | Current precision | Current F1 | FP | FN |
|---|---|---|---|---|---|---|---|
| 1.0 | 0.783 | 0.362 | 0.783 | 0.362 | 0.495 | 83 | 13 |
| 1.5 | 0.650 | 0.542 | 0.650 | 0.549 | 0.595 | 32 | 21 |
| 2.0 (operating) | 0.583 | 0.636 | 0.583 | 0.648 | 0.614 | 19 | 25 |
| 2.5 | 0.450 | 0.771 | 0.450 | 0.794 | 0.574 | 7 | 33 |
| 3.0 | 0.450 | 0.771 | 0.450 | 0.794 | 0.574 | 7 | 33 |

### False negatives (risky, missed)

**#18 · pinterest_privacy** (score 0, labelled: data_sharing)
> May access and share user information in relation to a legal claim, litigation, regulatory proceeding or policy violation.
- Matched: nothing at or above threshold
- Category scores: none

**#60 · pinterest_privacy** (score 1.5, labelled: data_sharing, ambiguous)
> Advertisers or other partners: Online advertisers and other third parties provide information to us about you to measure, report on or improve the performance of ads we show you on and off Pinterest, or to help us better understand what kinds of ads to show you.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.5}

**#70 · steam_terms** (score 0, labelled: data_sharing)
> Further, you acknowledge and agree that any host of an online multiplayer game distributed through Steam ("External Host") may report your use of Cheats, unauthorized process tampering or Automation to Valve, and Valve may communicate your history of use thereof to External Hosts within the boundaries of the Steam Privacy Policy.
- Matched: nothing at or above threshold
- Category scores: none

**#107 · pinterest_privacy** (score 1.0, labelled: data_sharing, ambiguous)
> For example, we may receive information about your visits to an advertiser's site, or purchases you made from them, or information about your interests from a third-party service, which we might use to help show you ads on and off Pinterest.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#109 · steam_terms** (score 1.5, labelled: liability)
> If you don't agree to the amendments or to any of the terms in this Agreement, your only remedy is to cancel your Account or to cease use of the affected Subscription(s).
- Matched: nothing at or above threshold
- Category scores: {'auto_renewal': 1.5}

**#112 · atlassian_privacy** (score 0, labelled: data_retention, ambiguous)
> For example, we continue to display messages you sent to the users that received them and continue to display content you provided.
- Matched: nothing at or above threshold
- Category scores: none

**#126 · pinterest_privacy** (score 0, labelled: data_retention, ambiguous)
> We keep your information only so long as we need it to provide Pinterest to you and fulfill the purposes described in this policy.
- Matched: nothing at or above threshold
- Category scores: none

**#135 · atlassian_privacy** (score 1.0, labelled: data_sharing)
> If you are an administrator for a particular site or group of users within the Services, we may disclose your contact information to current or past Service users, for the purpose of facilitating Service-related requests.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#136 · snap_terms** (score 0, labelled: liability)
> While we integrate certain safeguards into AI Features, Outputs may not be reviewed in advance and may be inaccurate, incomplete, misleading, offensive, objectionable, inappropriate, infringing, unsuitable, unlawful, unfit for particular purposes, or the same or similar to content generated for other users of the Services.
- Matched: nothing at or above threshold
- Category scores: none

**#142 · pinterest_privacy** (score 0, labelled: data_sharing, ambiguous)
> Technical service partners: We sometimes receive information about you from technical service partners, including from marketing firms, as well as from partners that help us power the ads we show to you on and off Pinterest (learn more here).
- Matched: nothing at or above threshold
- Category scores: none

**#168 · pinterest_privacy** (score 1.0, labelled: data_sharing, ambiguous)
> It is in our interest to enable business accounts and advertisers to view and understand how their ads or content performed and the audience that viewed or interacted with their ads or content.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#169 · pinterest_privacy** (score 0, labelled: data_retention, ambiguous)
> We keep your communications with us (for example, where you contact us for customer support or otherwise communicate with us) for a period of 2 years.
- Matched: nothing at or above threshold
- Category scores: none

**#178 · snap_terms** (score 0, labelled: liability, ambiguous)
> We may take any of these actions at any time for any reason, and when we do, we may not provide you with any notice beforehand.
- Matched: nothing at or above threshold
- Category scores: none

**#217 · pinterest_terms** (score 0, labelled: data_sharing)
> We'll use your interests to show you content and ads on and off Pinterest that are relevant to you.
- Matched: nothing at or above threshold
- Category scores: none

**#221 · whatsapp_privacy** (score 1.0, labelled: data_retention)
> Please remember that when you delete your account, it does not affect your information related to the groups you created or the information other users have relating to you, such as their copy of the messages you sent them.
- Matched: nothing at or above threshold
- Category scores: {'data_retention': 1.0}

**#272 · whatsapp_privacy** (score 0, labelled: data_sharing, ambiguous)
> Your phone number, profile name and photo, "about" information, last seen information, and message receipts are available to anyone who uses our Services, although you can configure your Services settings to manage certain information available to other users, including businesses, with whom you communicate.
- Matched: nothing at or above threshold
- Category scores: none

**#279 · whatsapp_privacy** (score 1.5, labelled: data_sharing)
> If you interact with a third-party service or another Meta Company Product linked through our Services, such as when you use the in-app player to play content from a third-party platform, information about you, like your IP address and the fact that you are a WhatsApp user, may be provided to such third party or Meta Company Product.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.5}

**#304 · pinterest_terms** (score 1.5, labelled: arbitration)
> For any actions not subject to Section 11 (Arbitration), the exclusive place of jurisdiction for any claim, dispute, or controversy arising from or in connection with these Terms or the Service is San Francisco County, California, or the United States District Court for the Northern District of California, and such disputes will be determined under California law.
- Matched: nothing at or above threshold
- Category scores: {'arbitration': 1.5}

**#307 · steam_terms** (score 1.0, labelled: liability, ambiguous)
> You understand that this Agreement (including applicable Subscription Terms) does not entitle you to future updates (unless to the extent required by applicable law), new versions or other enhancements of the Content and Services associated with a particular Subscription, although Valve may choose to provide such updates, etc. in its sole discretion.
- Matched: nothing at or above threshold
- Category scores: {'auto_renewal': 1.0}

**#327 · snap_terms** (score 1.0, labelled: liability)
> YOU UNDERSTAND AND AGREE THAT YOU MAY BE EXPOSED TO CONTENT THAT MIGHT BE OFFENSIVE, ILLEGAL, MISLEADING, OR OTHERWISE INAPPROPRIATE, NONE OF WHICH WE OR OUR AFFILIATES WILL BE RESPONSIBLE FOR.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#348 · steam_terms** (score 1.0, labelled: auto_renewal, ambiguous)
> Steam Wallet funds do not constitute a personal property right, have no value outside Steam and can only be used to order Subscriptions and related content via Steam (including but not limited to games and other applications offered through the Steam Store, or in a Steam Subscription Marketplace) and Hardware.
- Matched: nothing at or above threshold
- Category scores: {'auto_renewal': 1.0}

**#363 · pinterest_privacy** (score 0, labelled: data_retention, ambiguous)
> We keep your information only so long as necessary for the purposes identified in this Privacy Policy, which include providing our Service, or for other legitimate purposes, such as complying with legal obligations, enforcing and preventing violations of our Terms, to fight spam, or protecting or defending our rights, property and users.
- Matched: nothing at or above threshold
- Category scores: none

**#380 · snap_terms** (score 1.0, labelled: arbitration)
> Arbitration procedures are typically more limited, more efficient and less costly than rules applicable in court and are subject to very limited review by a court.
- Matched: nothing at or above threshold
- Category scores: {'arbitration': 1.0}

**#387 · atlassian_privacy** (score 0, labelled: data_retention)
> In some cases, we may not be able to remove your information, in which case we will let you know if we are unable to and why.
- Matched: nothing at or above threshold
- Category scores: none

**#392 · pinterest_privacy** (score 0, labelled: data_sharing)
> For example, we would let an advertiser know that a particular Pin has been saved by certain people.
- Matched: nothing at or above threshold
- Category scores: none

### False positives (benign, flagged)

**#46 · atlassian_privacy** (score 8.25, labelled: benign)
> Opt out of "sales", "sharing", and "targeted advertising": You may also opt out of "sales" of personal information to third parties, "sharing" of personal information for purposes of cross-context behavioral advertising, and "targeted advertising" by clicking here and following the instructions.
- Matched: targeted advertising, third parties, cross-context behavioral advertising
- Category scores: {'data_sharing': 8.25}

**#56 · snap_terms** (score 2.0, labelled: benign)
> You are responsible for any mobile charges that you may incur for using our Services.
- Matched: you are responsible for any mobile charges
- Category scores: {'liability': 2.0}

**#65 · snap_terms** (score 6.0, labelled: benign)
> IF THIS CLASS ACTION WAIVER IS LIMITED, VOIDED OR FOUND UNENFORCEABLE, THEN, UNLESS THE PARTIES MUTUALLY AGREE OTHERWISE, THE PARTIES' AGREEMENT TO ARBITRATE SHALL BE NULL AND VOID WITH RESPECT TO SUCH PROCEEDING SO LONG AS THE PROCEEDING IS PERMITTED TO PROCEED AS A CLASS ACTION.
- Matched: class action waiver, agreement to arbitrate, class action
- Category scores: {'arbitration': 6.0}

**#75 · snap_terms** (score 2.4, labelled: benign)
> If Snap is the party initiating an arbitration against you, Snap will pay all costs associated with the arbitration, including the entire filing fee.
- Matched: you, snap will pay all costs
- Category scores: {'arbitration': 0.4, 'liability': 2.0}

**#80 · steam_terms** (score 2.0, labelled: benign)
> Within any twenty-four (24) hour period, the total amount stored in your Steam Wallet plus the total amount spent out of your Steam Wallet, in the aggregate, may not exceed US$2,000 or its equivalent in your applicable local currency -- attempted deposits into your Steam Wallet that exceed this threshold may not be credited to your Steam Wallet until your activity falls below this threshold.
- Matched: not be credited
- Category scores: {'auto_renewal': 2.0}

**#84 · pinterest_terms** (score 3.0, labelled: benign)
> If you choose to submit comments, ideas, or feedback, you agree that we have no obligation to keep your feedback confidential or to compensate you for the feedback.
- Matched: we have no obligation
- Category scores: {'liability': 3.0}

**#94 · steam_terms** (score 4.0, labelled: benign, ambiguous)
> In addition, you are responsible for any charges incurred to third-party vendors or content providers before your cancellation.
- Matched: you are responsible for any charges
- Category scores: {'data_sharing': 1.0, 'auto_renewal': 1.0, 'liability': 2.0}

**#106 · snap_terms** (score 3.0, labelled: benign, ambiguous)
> This means, among other things, that you will not be entitled to any compensation if your content, including videos, photos, sound recordings, musical compositions, name, image, likeness, or voice included in your content are used by us, our affiliates, users of the Services, or our business partners.
- Matched: affiliates, business partners
- Category scores: {'data_sharing': 3.0}

**#130 · whatsapp_privacy** (score 2.0, labelled: benign)
> It also explains the steps we take to protect your privacy, like building our Services so delivered messages aren't stored by us and giving you control over who you communicate with on our Services.
- Matched: aren't stored by us and giving you control
- Category scores: {'liability': 2.0}

**#160 · whatsapp_privacy** (score 2.0, labelled: benign)
> You share your information (including messages) as you use and communicate through our Services.
- Matched: share your information
- Category scores: {'data_sharing': 2.0}

**#164 · atlassian_privacy** (score 3.0, labelled: benign)
> For complaints regarding EU-U.S. DPF, the UK Extension to the EU-U.S. DPF, and Swiss-U.S. DPF compliance not resolved by any of the other DPF mechanisms, you have the possibility, under certain conditions, to invoke binding arbitration.
- Matched: binding arbitration
- Category scores: {'arbitration': 3.0}

**#174 · steam_terms** (score 3.0, labelled: benign)
> However, Subscriptions are not transferable, and even if your access to a Subscription for a particular game or application is terminated, the original activation key will not be able to be registered to any other account, even if the Subscription was obtained in a retail store.
- Matched: even if the subscription was obtained in a retail store
- Category scores: {'auto_renewal': 1.0, 'data_retention': 2.0}

**#192 · snap_terms** (score 4.5, labelled: benign)
> Notwithstanding any other provision of this Agreement, the Arbitration Agreement or ADR Services' Rules, disputes regarding the interpretation, applicability or enforceability of this waiver may be resolved only by a court and not by an arbitrator.
- Matched: arbitration agreement, disputes, resolved only by a court and not by an arbitrator
- Category scores: {'arbitration': 4.5}

**#274 · snap_terms** (score 3.0, labelled: benign)
> So we cannot - and do not - guarantee that other users or the content they provide through the Services will comply with our Terms, Community Guidelines or our other terms, policies or guidelines.
- Matched: we cannot - and do not - guarantee
- Category scores: {'liability': 3.0}

**#290 · steam_terms** (score 2.0, labelled: benign)
> In particular, maintain full backups of any system that you choose to install Beta Software on.
- Matched: backups
- Category scores: {'data_retention': 2.0}

**#336 · atlassian_privacy** (score 2.0, labelled: benign)
> Where we retain information to develop and improve our Services, we take steps to de-identify the information.
- Matched: retain information
- Category scores: {'data_retention': 2.0}

**#344 · whatsapp_privacy** (score 2.0, labelled: benign, ambiguous)
> If a message cannot be delivered immediately (for example, if the recipient is offline), we keep it in encrypted form on our servers for up to 30 days as we try to deliver it.
- Matched: keep it in encrypted form on our servers for up to
- Category scores: {'data_retention': 2.0}

**#385 · atlassian_privacy** (score 2.0, labelled: benign, ambiguous)
> International transfers within the Atlassian Companies: To facilitate our global operations, we transfer information globally and allow access to that information from countries in which the Atlassian owned or operated companies have operations for the purposes described in this privacy policy.
- Matched: transfers within the atlassian companies: to facilitate our global operations, we transfer information
- Category scores: {'data_sharing': 2.0}

**#399 · pinterest_privacy** (score 2.0, labelled: benign)
> This is so that they can make informed decisions (such as what kinds of ad campaigns they may want to run, the type of audience they want to reach and the types of content that users enjoy the most).
- Matched: ad campaigns
- Category scores: {'data_sharing': 2.0}

## Former holdout (150 random), in-sample

### Confusion matrix (current)

| | Predicted risky | Predicted benign |
|---|---|---|
| **Labelled risky** | 18 (TP) | 2 (FN) |
| **Labelled benign** | 7 (FP) | 123 (TN) |

### Recall by category

| Category | Sentences | Flagged by v4 | Flagged by current | Current recall | With the right category |
|---|---|---|---|---|---|
| Data sharing | 3 | 2 | 2 | 0.67 | 2 |
| Arbitration & disputes | 6 | 5 | 5 | 0.83 | 5 |
| Auto-renewal & billing | 3 | 3 | 3 | 1.00 | 3 |
| Liability & warranties | 8 | 8 | 8 | 1.00 | 8 |
| Data retention | 0 | 0 | 0 | n/a | 0 |

### Thresholds, before and after tuning

| Threshold | v4 recall | v4 precision | Current recall | Current precision | Current F1 | FP | FN |
|---|---|---|---|---|---|---|---|
| 1.0 | 1.000 | 0.328 | 1.000 | 0.328 | 0.494 | 41 | 0 |
| 1.5 | 0.950 | 0.528 | 0.950 | 0.528 | 0.679 | 17 | 1 |
| 2.0 (operating) | 0.900 | 0.720 | 0.900 | 0.720 | 0.800 | 7 | 2 |
| 2.5 | 0.650 | 0.765 | 0.650 | 0.765 | 0.703 | 4 | 7 |
| 3.0 | 0.650 | 0.812 | 0.650 | 0.812 | 0.722 | 3 | 7 |

### False negatives (risky, missed)

**#6 · slack_privacy** (score 1.0, labelled: data_sharing)
> For Workspaces registered to corporate entities, Slack may share Information with consent of the Workspace primary owner or authorized corporate officer, or their designee.
- Matched: nothing at or above threshold
- Category scores: {'data_sharing': 1.0}

**#116 · discord_terms** (score 1.5, labelled: arbitration)
> The Parties clearly and unmistakably agree that the arbitrator, and not any federal, state, or local court or agency, shall have exclusive authority to resolve any question, dispute, or controversy concerning the existence, scope, validity, enforceability, or applicability of this Agreement to Arbitrate, including whether any particular claim or dispute is subject to arbitration and whether all or any part of this Agreement to Arbitrate is void or voidable.
- Matched: nothing at or above threshold
- Category scores: {'arbitration': 1.5}

### False positives (benign, flagged)

**#3 · dropbox_terms** (score 4.0, labelled: benign)
> This includes disputes arising out of or relating to the interpretation or application of this "Mandatory Arbitration Provisions" section, including its scope, enforceability, revocability, or validity.
- Matched: disputes, mandatory arbitration
- Category scores: {'arbitration': 4.0}

**#4 · spotify_terms** (score 3.0, labelled: benign)
> Unless we inform you otherwise, we will allow you to retain access to the Paid Subscription for the remainder of the then-current billing period, after which we will downgrade your account to the free version of the Spotify Service.
- Matched: subscription for the remainder of the then-current billing
- Category scores: {'auto_renewal': 2.0, 'data_retention': 1.0}

**#48 · nytimes_terms** (score 5.0, labelled: benign)
> We do not have the ability to initiate, cancel, or refund such a third-party subscription on your behalf, but we do have the ability to make changes to your subscription entitlements in connection with such third-party subscriptions (for example, by turning off your entitlement to a subscription if you canceled it through a third-party).
- Matched: not have the ability to initiate, cancel, or refund, subscriptions, canceled
- Category scores: {'data_sharing': 1.5, 'auto_renewal': 3.5}

**#89 · nytimes_terms** (score 2.85, labelled: benign, ambiguous)
> Under Section 5.1 (Representation and warranties; Indemnification; Limitations of Liabilities) of the Terms of Service, you do not have to indemnify and hold harmless NYTimes or any Indemnified Parties to the extent any fraud, negligence or misconduct by NYTimes or any Indemnified Party contributed to the liability and costs.
- Matched: warranties, indemnification, indemnify, hold harmless, liability
- Category scores: {'liability': 2.85}

**#95 · zoom_terms** (score 4.0, labelled: benign)
> The parties agree that any disputes with respect to settlement offer(s) or offer(s) of judgment in a Mass Filing are to be resolved by a single arbitrator to the extent such offers contain the same material terms.
- Matched: disputes, resolved by a single arbitrator
- Category scores: {'arbitration': 4.0}

**#114 · wikimedia_privacy** (score 2.0, labelled: benign)
> Under this Policy, we may share your information only under particular situations, which you can learn more about in the "When May We Share Your Information" section of this Privacy Policy.
- Matched: share your information
- Category scores: {'data_sharing': 2.0}

**#150 · nytimes_terms** (score 3.0, labelled: benign, ambiguous)
> If you do not pay us charges you owe us on time (including if any correct charge to your credit or debit card is not authorized), we may suspend or terminate your access to the Services (and we reserve the right to pursue any available legal remedy to collect the amount owed by you).
- Matched: you do not pay us charges
- Category scores: {'liability': 2.0, 'data_retention': 1.0}

## Development (150 random), in-sample

### Confusion matrix (current)

| | Predicted risky | Predicted benign |
|---|---|---|
| **Labelled risky** | 21 (TP) | 0 (FN) |
| **Labelled benign** | 11 (FP) | 118 (TN) |

### Recall by category

| Category | Sentences | Flagged by v4 | Flagged by current | Current recall | With the right category |
|---|---|---|---|---|---|
| Data sharing | 4 | 4 | 4 | 1.00 | 4 |
| Arbitration & disputes | 2 | 2 | 2 | 1.00 | 2 |
| Auto-renewal & billing | 6 | 6 | 6 | 1.00 | 6 |
| Liability & warranties | 8 | 8 | 8 | 1.00 | 8 |
| Data retention | 1 | 1 | 1 | 1.00 | 1 |

### Thresholds, before and after tuning

| Threshold | v4 recall | v4 precision | Current recall | Current precision | Current F1 | FP | FN |
|---|---|---|---|---|---|---|---|
| 1.0 | 1.000 | 0.333 | 1.000 | 0.328 | 0.494 | 43 | 0 |
| 1.5 | 1.000 | 0.512 | 1.000 | 0.512 | 0.677 | 20 | 0 |
| 2.0 (operating) | 1.000 | 0.656 | 1.000 | 0.656 | 0.792 | 11 | 0 |
| 2.5 | 0.714 | 0.750 | 0.714 | 0.750 | 0.732 | 5 | 6 |
| 3.0 | 0.714 | 0.750 | 0.714 | 0.750 | 0.732 | 5 | 6 |

### False negatives (risky, missed)

None.

### False positives (benign, flagged)

**#12 · dropbox_terms** (score 2.0, labelled: benign)
> You hereby acknowledge that Dropbox is not a party to any agreement that you enter into as a result of the use of any document that you create or use through the Services.
- Matched: not a party to
- Category scores: {'liability': 2.0}

**#14 · paypal_terms** (score 3.0, labelled: benign)
> If you used Pay with Rewards to fund your transaction, your refund will be processed back as a dollar amount: depending on your card agreement with your issuer, your issuer may or may not credit your purchase back to your reward balance.
- Matched: refund, not credit
- Category scores: {'auto_renewal': 3.0}

**#34 · paypal_terms** (score 3.0, labelled: benign)
> Otherwise, you will be charged the Standard Dispute fee for each dispute.
- Matched: will be charged
- Category scores: {'arbitration': 1.0, 'auto_renewal': 2.0}

**#65 · nytimes_terms** (score 3.0, labelled: benign)
> We will give you reasonable notice (of at least 30 days) if we do so and provide you an opportunity to cancel or change your subscription before applying those changes to your subscription, product or service.
- Matched: cancel or change your subscription before, subscription
- Category scores: {'auto_renewal': 3.0}

**#67 · paypal_terms** (score 3.0, labelled: benign)
> The Dispute fee will be charged in the currency which you selected for the original transaction listing.
- Matched: will be charged
- Category scores: {'arbitration': 1.0, 'auto_renewal': 2.0}

**#81 · netflix_terms** (score 3.0, labelled: benign)
> Any arguments that one or more of the waivers described in this section are void, voidable, unconscionable, or otherwise unenforceable as written must be resolved by a court of competent jurisdiction, not by an arbitrator.
- Matched: resolved by a court of competent jurisdiction, not by an arbitrator
- Category scores: {'arbitration': 3.0}

**#84 · wikimedia_privacy** (score 2.0, labelled: benign)
> If you are visiting Wikimedia Sites with your mobile device, we use your IP address to provide anonymized or aggregated information to service providers regarding the volume of usage in certain areas.
- Matched: provide anonymized or aggregated information to service providers
- Category scores: {'data_sharing': 2.0}

**#87 · spotify_terms** (score 2.0, labelled: benign)
> This opt-out notice must be sent within thirty (30) days of when we notify users of the change and include: (1) your name, address, email address associated with your Spotify account, phone number, and Spotify username.
- Matched: must be sent within
- Category scores: {'arbitration': 2.0}

**#111 · dropbox_terms** (score 3.0, labelled: benign)
> We welcome feedback, but note that we may use comments or suggestions without any obligation to you.
- Matched: without any obligation
- Category scores: {'liability': 3.0}

**#135 · slack_privacy** (score 2.0, labelled: benign)
> Customers determine their own policies and practices for the sharing and disclosure of Information to third parties.
- Matched: sharing and disclosure of information to third parties
- Category scores: {'data_sharing': 2.0}

**#143 · discord_terms** (score 3.0, labelled: benign)
> We have the right, but not the obligation, to review such reports and take enforcement actions at our discretion.
- Matched: we have the right, but not the obligation
- Category scores: {'liability': 3.0}

## Benchmark (40 picked), in-sample

### Confusion matrix (current)

| | Predicted risky | Predicted benign |
|---|---|---|
| **Labelled risky** | 20 (TP) | 0 (FN) |
| **Labelled benign** | 0 (FP) | 20 (TN) |

### Recall by category

| Category | Sentences | Flagged by v4 | Flagged by current | Current recall | With the right category |
|---|---|---|---|---|---|
| Data sharing | 4 | 4 | 4 | 1.00 | 4 |
| Arbitration & disputes | 4 | 4 | 4 | 1.00 | 4 |
| Auto-renewal & billing | 4 | 4 | 4 | 1.00 | 4 |
| Liability & warranties | 5 | 5 | 5 | 1.00 | 5 |
| Data retention | 3 | 3 | 3 | 1.00 | 3 |

### Thresholds, before and after tuning

| Threshold | v4 recall | v4 precision | Current recall | Current precision | Current F1 | FP | FN |
|---|---|---|---|---|---|---|---|
| 1.0 | 1.000 | 0.870 | 1.000 | 0.870 | 0.930 | 3 | 0 |
| 1.5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| 2.0 (operating) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| 2.5 | 0.850 | 1.000 | 0.850 | 1.000 | 0.919 | 0 | 3 |
| 3.0 | 0.850 | 1.000 | 0.850 | 1.000 | 0.919 | 0 | 3 |

### False negatives (risky, missed)

None.

### False positives (benign, flagged)

None.
