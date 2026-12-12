# AI Shopping Assistant - Detailed Test Case Results

*Generated on: 2026-10-21 22:10:58*

# Model: `mock-baseline`

**Overall Score:** 62.5% | **Schema Valid:** 50/50 | **Category Acc:** 60.0%

---

### Test #1: "looking for a navy blazer for a job interview, max 3k"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Blazers` | Predicted: `None` | Mismatch
- **Filters (F1: 67%):**
  - `color`: Mismatch (Expected: Navy Blue, Got: None)
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 3000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "looking for a navy blazer for ",
  "occasion": "job interview",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "job interview"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #2: "Adidas running shoes size 42 please"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Sports Shoes` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Mismatch (Expected: Adidas, Got: None)
  - `size`: Mismatch (Expected: 42, Got: None)
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': None, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Match

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Adidas running shoes size 42 p",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #3: "need a green dress for my sisters engagement, around 2000 EGP max"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Dresses` | Predicted: `None` | Mismatch
- **Filters (F1: 67%):**
  - `color`: Mismatch (Expected: Green, Got: None)
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "need a green dress for my sist",
  "occasion": "engagement",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "engagement"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #4: "عايز قميص أبيض كلاسيك للعمل أقل من 800 جنيه"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `Shirts` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Mismatch (Expected: White, Got: None)
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Men, Got: None)
  - `occasion`: Mismatch (Expected: work, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 800, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز قميص أبيض كلاسيك للعمل أق",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #5: "عايزة شنطة سوداء جلد للمشاوير اليومية"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `Handbags` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Mismatch (Expected: Black, Got: None)
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Women, Got: None)
  - `occasion`: Mismatch (Expected: everyday, Got: None)
- **Budget:** Expected: `{'min': None, 'max': None, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Match

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايزة شنطة سوداء جلد للمشاوير ",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #6: "عايز كوتشي أسود for everyday use under 1500 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `Casual Shoes` | Predicted: `None` | Mismatch
- **Filters (F1: 67%):**
  - `color`: Mismatch (Expected: Black, Got: None)
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 1500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز كوتشي أسود for everyday u",
  "occasion": "everyday",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "everyday"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #7: "looking for wireless noise cancelling headphones under 2000"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Headphones` | Predicted: `None` | Mismatch
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "looking for wireless noise can",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #8: "عايز سماعات بلوتوث Anker للمذاكرة والجيم"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `Headphones` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Mismatch (Expected: Anker, Got: None)
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: sports / training, Got: None)
- **Budget:** Expected: `{'min': None, 'max': None, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Match

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز سماعات بلوتوث Anker للمذا",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #9: "portable bluetooth speaker with bass for outdoor party max 1200 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Speakers` | Predicted: `None` | Mismatch
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 1200, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "portable bluetooth speaker wit",
  "occasion": "party",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "party"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #10: "عايز صب سماعة بلوتوث للحفلات under 1000"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `Speakers` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: party, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 1000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز صب سماعة بلوتوث للحفلات u",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #11: "lavender scented candles for bedroom relaxation under 400 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Candles` | Predicted: `None` | Mismatch
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 400, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "lavender scented candles for b",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #12: "عايز شمع معطر فانيليا لديكور الصالون"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `Candles` | Predicted: `None` | Mismatch
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': None, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Match

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز شمع معطر فانيليا لديكور ا",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #13: "smartwatch with heart rate monitor, Xiaomi brand, under 1500"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Smartwatches` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Mismatch (Expected: Xiaomi, Got: None)
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 1500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "smartwatch with heart rate mon",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #14: "fast charging power bank 20000mAh for travel under 800 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Power Banks` | Predicted: `None` | Mismatch
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 800, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "fast charging power bank 20000",
  "occasion": "travel",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "travel"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #15: "luxury perfume gift set for men under 1500 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Gift Sets` | Predicted: `None` | Mismatch
- **Filters (F1: 67%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Men, Got: None)
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 1500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "luxury perfume gift set for me",
  "occasion": "gift",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "gift"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #16: "عايزة طقم هدية عطور ومستحضرات حريمي لعيد ميلاد صاحبتي"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `Gift Sets` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Women, Got: None)
  - `occasion`: Mismatch (Expected: birthday, Got: gift)
- **Budget:** Expected: `{'min': None, 'max': None, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Match

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايزة طقم هدية عطور ومستحضرات ",
  "occasion": "gift",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "gift"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #17: "warm white fairy lights 10 meters for room decoration under 300"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Lighting & Fairy Lights` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Mismatch (Expected: White, Got: None)
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 300, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "warm white fairy lights 10 met",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #18: "حبل نور ليد للزينة والديكور under 250 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `Lighting & Fairy Lights` | Predicted: `None` | Mismatch
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 250, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "حبل نور ليد للزينة والديكور un",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #19: "birthday party balloons and decoration set under 400 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Party Supplies` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: birthday, Got: party)
- **Budget:** Expected: `{'min': None, 'max': 400, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "birthday party balloons and de",
  "occasion": "party",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "party"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #20: "16-piece modern porcelain dinnerware plates set under 1800"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Tableware & Dinnerware` | Predicted: `None` | Mismatch
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 1800, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "16-piece modern porcelain dinn",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #21: "I'm preparing for a graduation dinner with a budget of 3000 EGP."

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 3000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "I'm preparing for a graduation",
  "occasion": "graduation party",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "graduation party"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #22: "Going on a beach vacation next week, budget is 2500 EGP."

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Going on a beach vacation next",
  "occasion": "beach",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "beach"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #23: "I need to prepare for university, my budget is around 3500 EGP."

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 3500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "I need to prepare for universi",
  "occasion": "university",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "university"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #24: "I'm hosting a birthday party at home with a budget of 2000 EGP."

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: birthday, Got: party)
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "I'm hosting a birthday party a",
  "occasion": "party",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "party"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #25: "عايزة أجهز لفرح صاحبتي وميزانيتي 4500 جنيه"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Women, Got: None)
  - `occasion`: Mismatch (Expected: wedding, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 4500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايزة أجهز لفرح صاحبتي وميزاني",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #26: "عايز أجهز لمقابلة عمل مهمة في شركة إنترناشونال وميزانيتي 3500 جنيه"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Men, Got: None)
  - `occasion`: Mismatch (Expected: job interview, Got: work)
- **Budget:** Expected: `{'min': None, 'max': 3500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز أجهز لمقابلة عمل مهمة في ",
  "occasion": "work",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "work"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #27: "عايز اجهز للـ gym والتمرين، ميزانيتي 2500 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز اجهز للـ gym والتمرين، مي",
  "occasion": "sports / training",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "sports / training"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #28: "رايح رحلة سفاري camping ومحتاج اجهز كل حاجتي، budget around 3000"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 3000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "رايح رحلة سفاري camping ومحتاج",
  "occasion": "travel",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "travel"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #29: "Planning a romantic candlelight anniversary dinner at home, budget 2000 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: party, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Planning a romantic candleligh",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #30: "عايز اجهز لسفرية أوروبا في الشتا، ميزانيتي 6000 جنيه"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: travel, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 6000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز اجهز لسفرية أوروبا في الش",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #31: "Preparing for back to school for my teenage daughter, budget 2500 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 67%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Women, Got: None)
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Preparing for back to school f",
  "occasion": "school",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "school"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #32: "I'm setting up a cozy work from home office desk, budget 3000 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 3000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "I'm setting up a cozy work fro",
  "occasion": "work",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "work"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #33: "عايز اشتري هدايا عيد الأم لمامتي، ميزانية 3000 جنيه"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Women, Got: None)
  - `occasion`: Mismatch (Expected: gift, Got: eid)
- **Budget:** Expected: `{'min': None, 'max': 3000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز اشتري هدايا عيد الأم لمام",
  "occasion": "eid",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "eid"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #34: "عايز outfit شيك for casual date night, budget max 2500 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: everyday, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 2500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز outfit شيك for casual dat",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #35: "Going on a weekend glamping retreat in the desert, budget 3500 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: travel, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 3500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Going on a weekend glamping re",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #36: "عايز أجهز لعزومة رمضان في بيتي ومحتاج حاجات للسفرة والديكور، ميزانية 2500"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: eid, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 2500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز أجهز لعزومة رمضان في بيتي",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #37: "I'm graduating from college next month, need full preparation, budget 4000 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: graduation party, Got: university)
- **Budget:** Expected: `{'min': None, 'max': 4000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "I'm graduating from college ne",
  "occasion": "university",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "university"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #38: "عايز أجهز لماتش كورة وتمرين أسبوعي مع صحابي under 1800 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Men, Got: None)
  - `occasion`: Mismatch (Expected: sports / training, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 1800, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز أجهز لماتش كورة وتمرين أس",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #39: "I'm preparing for a graduation dinner with a budget of 2000 EGP. I already have plates and shoes."

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "I'm preparing for a graduation",
  "occasion": "graduation party",
  "categories": [],
  "already_owned_items": [
    "plates"
  ],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "graduation party"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #40: "Going on a beach trip with 2000 EGP budget. I already have sunglasses and flip flops."

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Going on a beach trip with 200",
  "occasion": "beach",
  "categories": [],
  "already_owned_items": [
    "sunglasses"
  ],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "beach"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #41: "I need to prepare for university, budget 2500 EGP. I already bought a backpack."

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "I need to prepare for universi",
  "occasion": "university",
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "university"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #42: "عايز اجهز لمصيف على البحر ومعايا 2000 جنيه، بس معايا نضارة شمس وشبشب خلاص"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: beach, Got: None)
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز اجهز لمصيف على البحر ومعا",
  "occasion": null,
  "categories": [],
  "already_owned_items": [
    "نضارة شمس وشبشب خلاص"
  ],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #43: "Hosting a birthday party at home, budget 1500 EGP. I already have candles and a speaker."

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: birthday, Got: party)
- **Budget:** Expected: `{'min': None, 'max': 1500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Hosting a birthday party at ho",
  "occasion": "party",
  "categories": [],
  "already_owned_items": [
    "candles"
  ],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "party"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #44: "رايح انترفيو شغل جديد ومعايا 2000 جنيه، بس عندي بليزر كحلي وجزمة رسمية"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 67%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Mismatch (Expected: Men, Got: None)
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "رايح انترفيو شغل جديد ومعايا 2",
  "occasion": "job interview",
  "categories": [],
  "already_owned_items": [
    "بليزر كحلي وجزمة رسمية"
  ],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "job interview"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #45: "عايز اجهز للـ gym ومعايا 2000 EGP، بس عندي كوتشي رياضي خلاص"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز اجهز للـ gym ومعايا 2000 ",
  "occasion": "sports / training",
  "categories": [],
  "already_owned_items": [
    "كوتشي رياضي خلاص"
  ],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "sports / training"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #46: "Preparing for dinner party with 2500 budget. I already have tableware and candles."

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Preparing for dinner party wit",
  "occasion": "party",
  "categories": [],
  "already_owned_items": [
    "tableware"
  ],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "party"
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #47: "Can you help me shop for something nice?"

- **Status:** `PASS` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': None, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Match

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Can you help me shop for somet",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #48: "عايز اشتري حاجة حلوة ومش عارف ايه بالظبط"

- **Status:** `PASS` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': None, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Match

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز اشتري حاجة حلوة ومش عارف ",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

### Test #49: "I want to buy some gifts but have no idea what to choose"

- **Status:** `PASS` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: gift, Got: None)
- **Budget:** Expected: `{'min': None, 'max': None, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Match

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "I want to buy some gifts but h",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "en"
}
```

</details>

---

### Test #50: "محتاج help في الشوبينج for an upcoming event بس لسه محددتش"

- **Status:** `PASS` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': None, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Match

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "محتاج help في الشوبينج for an ",
  "occasion": null,
  "categories": [],
  "already_owned_items": [],
  "clarifying_question": null,
  "filters": {
    "color": null,
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": null
  },
  "budget": {
    "min": null,
    "max": null,
    "currency": "EGP"
  },
  "language": "ar"
}
```

</details>

---

