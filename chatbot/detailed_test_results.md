# AI Shopping Assistant - Detailed Test Case Results

*Generated on: 2026-10-22 01:08:11*

# Model: `mock-baseline`

**Overall Score:** 70.3% | **Schema Valid:** 16/16 | **Category Acc:** 75.0%

---

### Test #1: "looking for a navy blazer for a job interview, max 3000 EGP"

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

### Test #2: "Anker wireless noise cancelling headphones under 2000"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `Headphones` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Mismatch (Expected: Anker, Got: None)
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "Anker wireless noise cancellin",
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

### Test #3: "عايز كيلو أرز مصري أبيض من الضحى أقل من 50 جنيه"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `Rice & Grains` | Predicted: `None` | Mismatch
- **Filters (F1: 0%):**
  - `color`: Mismatch (Expected: White, Got: None)
  - `brand`: Mismatch (Expected: Al-Doha, Got: None)
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 50, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز كيلو أرز مصري أبيض من الض",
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

### Test #4: "عايز كوتشي أسود size 42 for everyday use under 1500 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `Casual Shoes` | Predicted: `None` | Mismatch
- **Filters (F1: 50%):**
  - `color`: Mismatch (Expected: Black, Got: None)
  - `brand`: Match
  - `size`: Mismatch (Expected: 42, Got: None)
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 1500, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز كوتشي أسود size 42 for ev",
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

### Test #5: "I'm preparing for a graduation dinner with a budget of 3000 EGP."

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

### Test #6: "Going on a beach vacation next week, budget is 2500 EGP."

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

### Test #7: "عايزة أجهز لفرح صاحبتي وميزانيتي 4500 جنيه"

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

### Test #8: "عايز أجهز لحفلة عيد ميلاد في البيت وميزانيتي 2000 جنيه"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 0%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Mismatch (Expected: birthday, Got: gift)
- **Budget:** Expected: `{'min': None, 'max': 2000, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "عايز أجهز لحفلة عيد ميلاد في ا",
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

### Test #9: "عايز اجهز للـ gym والتمرين، ميزانيتي 2500 EGP"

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

### Test #10: "I want to cook Pasta Bolognese for dinner tonight, budget 450 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `en` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 450, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "I want to cook Pasta Bolognese",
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

### Test #11: "عايز أعمل كشري مصري في البيت وميزانيتي 250 جنيه"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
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
  "search_query": "عايز أعمل كشري مصري في البيت و",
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

### Test #12: "محتاج اشتري حاجات to make Chicken Shawarma at home under 350 EGP"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `mixed` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
  - `brand`: Match
  - `size`: Match
  - `gender`: Match
  - `occasion`: Match
- **Budget:** Expected: `{'min': None, 'max': 350, 'currency': 'EGP'}` | Predicted: `{'min': None, 'max': None, 'currency': 'EGP'}` | Mismatch

<details><summary>View Raw JSON</summary>

```json
{
  "request_type": "specific_product",
  "category": null,
  "search_query": "محتاج اشتري حاجات to make Chic",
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

### Test #13: "I'm preparing for a graduation dinner with a budget of 2000 EGP. I already have plates and shoes."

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

### Test #14: "عايز اعمل بيتزا في البيت ومعايا 300 جنيه، بس عندي دقيق وجبنة موتزاريلا خلاص"

- **Status:** `DIVERGED` | **Type:** Specific Product | **Language:** `ar` | **Latency:** 0.00s
- **Category:** Expected: `None` | Predicted: `None` | Match
- **Filters (F1: 100%):**
  - `color`: Match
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
  "search_query": "عايز اعمل بيتزا في البيت ومعاي",
  "occasion": null,
  "categories": [],
  "already_owned_items": [
    "دقيق وجبنة موتزاريلا خلاص"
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

### Test #15: "Can you help me shop for something nice?"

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

### Test #16: "عايز اشتري حاجة حلوة ومش عارف ايه بالظبط"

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

