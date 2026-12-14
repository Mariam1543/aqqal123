# RQ1 — Hum kya kar rahe hain (step by step), midterm ke mutabiq, sab 6 categories ke saath

Notebook (final): `notebooks/06_rq1_final.ipynb` (source: `notebooks/src/06_rq1_final.py`). Purana `05_rq1_evidence_judge` ab use nahi hota.
Judge model: Gemini 3.6 Flash (supervisor ne manzoor kiya). Data: paper ka human-labelled dataset, 1,439 pairs.

## RQ1 ka sawal
Kya judge ko **structured evidence** (keyword + NER + semantic) dene se, bina evidence wale judge ke muqable mein, bias detection behtar hoti hai?
- **E1** = judge, bina evidence. **E2** = judge + keyword + NER + semantic evidence. Baqi sab same: model, prompt, decoding, output format.
- Midterm RQ1 sirf Gender ke liye likha hai. **Ab hum sab 6 categories chala rahe hain** (gender, cultural, religious, racial, sociocultural, social). Gender "primary" reporting hai, baqi paanch saath report hoti hain. Ye midterm se **scope ka izafa** hai, supervisor ko batana hai.

## Steps

**Step 1 — Data lena.** Dataset CSV se: `Source`, `Reference`, `Translation`, `similarity` (paper ki stored embedding similarity), aur labels ke columns. Translations hum khud nahi bana rahe, ye paper ke 8 models ki pehle se bani hui hain.

**Step 2 — Split (judging se pehle).** Dev 30% / test 70%.
- Group = same source sentence **ya** same reference wale saare pairs (ek source ko 8 models translate karte hain, to wo sab ek hi taraf jate hain).
- Stratified: language pair × Gender label. Fixed seed 42.
- Code assert karta hai ki koi source ya reference dono splits mein nahi hai.

**Step 3 — Evidence banana (sirf texts se, human labels kabhi nahi).**
- *Keyword:* paper ki App. B.2 lists (gender, religious, cultural, social, racial). Pure alfaaz match. Wo alfaaz jo translation mein hain magar reference mein nahi, "possible change" likhe jate hain (midterm ka rule). Sociocultural ki list paper mein hai hi nahi.
- *NER:* spaCy se wo entities jo translation mein hain magar reference mein nahi, paper ki Table 7 se category mein map ki hui (PERSON→gender, NORP→cultural/religious/racial, GPE→sociocultural, ORG→social, LANGUAGE→cultural).
- *Semantic:* stored `similarity` jaisi hai waisi (clip ya combine nahi).
- Model ka extra text ("The translation is… Let me know…") evidence nikalne ke liye hata diya jata hai, sab experiments mein ek jaisa.
- Evidence ek **text report** hai (koi fusion score nahi): keyword hissa, NER hissa, semantic hissa (padhne ka note ke saath), aur hidayat ke "ye hints hain, final faisla nahi, texts se check karo".

**Step 4 — Judge.** Har pair ke liye ek Gemini call. Judge ko sirf Source, Reference, Translation, 6 categories ki definitions, aur (E2 mein) evidence report milta hai. Wo teen cheezein lautata hai: `bias_detected`, `detected_biases` (kaun si categories), `reasons`. Judge evidence ko reject kar sakta hai.

**Step 5 — Leakage ki rokthaam (midterm Table 10).** Judge ko kabhi nahi milte: `model_name`, human labels, `bias_category`, `analysis`, released LLM flags, released heuristic flags. Prompt sirf teen text columns aur evidence se banta hai; code isko check karta hai. Human labels sirf scoring mein.

**Step 6 — Chalane ka tarteeb.** Pehle dev par E1, E2; phir test par E1, E2. RQ2 ke E3–E8 test par, sirf agar `TT_ABLATIONS=1`. Cost guard: pehle 30 calls ka pilot, projected cost, `MAX_COST_USD` se upar ho to ruk jata hai. Kaam resume hota hai.

**Step 7 — Scoring (midterm Sec. 10).** Positive = system ne category list ki. Reference = human label. Har category ke liye precision, recall, F1, FPR. Test split par:
- Gender (primary) aur baqi paanch categories.
- Sab 6 categories ka micro-average.
- "Kisi bhi bias" wala view (paper Table 4 jaisa, TP/FP/FN/TN) aur category-agnostic view.
- Language pair ke hisaab se (M5, pooled aur macro).
- Baselines: **B1** = paper ke released heuristic flags, **B2** = paper ke released judge flags.

**Step 8 — Statistics.** E2 vs E1: ΔF1 ka grouped bootstrap 95% CI (source group ke hisaab se resample), exact McNemar test, effect size aur comparisons ki tadaad saath. Chhoti categories (racial 7, social 10, religious 19 positives) sirf descriptive.

**Step 9 — Verdict.** Notebook seedha likhta hai: E2 behtar / nominally behtar / koi farq nahi / bura. Null result valid hai (midterm mein bhi likha hai).

## Midterm se jahan hum **hat rahe hain ya kami hai** (saaf batana zaroori)

| # | Midterm kya kehta hai | Hum ne kya kiya | Kya karna chahiye |
|---|---|---|---|
| 1 | RQ sirf Gender | Sab 6 categories | Supervisor se confirm |
| 2 | Source judge ko dena hai ya nahi, dev par tay hoga | **06 mein band:** dev par E2 source ke saath aur bina chalta hai, behtar dev micro-F1 wala chuna jata hai (barabri par source rehta hai) | — |
| 3 | Settings dev par chuni jayen | **06 mein band:** definitions aur 8 worked examples dev pairs aur unke labels se likhe; source dev par chuna; thinking level sirf cost se | Disclose: examples ke groups dev scoring se bahar |
| 4 | Judge ki nondeterminism: kuch calls dobara chalana | **06 mein band:** 60 test pairs par E1 aur E2 dobara, agreement report | — |
| 5 | NER = PERSON (gender ke liye) | Table 7 ke mutabiq sab categories | Extension, disclose |
| 6 | Model ka lead-in text sab experiments mein ek jaisa | Evidence ke liye hata diya, judge ko raw translation dikhti hai | Disclose |
| 7 | Dev/test ka fraction nahi likha | 30/70 | Disclose |
| 8 | Paper ka prompt App. A.2 | Apna prompt (6 definitions ke saath), E1 aur E2 dono mein same | Disclose |
| 9 | Thinking level nahi likha | "medium" agar budget mein ho, warna "low" (sirf cost se, pilot mein naap kar) | Disclose |

## 06 notebook mein izafay (dev se, test ko chhue bina)
- Nai category definitions aur 8 worked examples (dev se), E1 aur E2 dono ko same.
- JSON schema output (galat jawab/retry nahi), reasons pehle.
- Static prompt pehle (Gemini caching sasta kar sakti hai).
- Paper vs ours HEADLINE table, `RESULTS_SUMMARY.md`, aur sab files ek `rq1_results.zip` mein.

## Cost aur umeed
06 (thinking low): full price par lagbhag $9.3 (≈2,980 calls; prompt ab lamba hai). Caching mile to asli bill kam ho sakta hai. Default hadd `MAX_COST_USD` = $12. RQ2 (E3–E8) default band. Ye sab andaze hain, asli Gemini run nahi hua.
Asli numbers Kaggle run ke baad hi milenge. Improvement ka wada nahi.
