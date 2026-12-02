# Zone 04 — Product Q&A Search

This product searches historical customer questions and answers for similar product questions. It shows the original answer and ASIN as evidence; it does not generate an answer when the data has no relevant match.

![Product Q&A Finder interface](../site/assets/screenshots/04-product-qa.png)

## Project layout

```text
04_generative_ai_llms/
├── training/       # Kaggle download, safe record parsing, compact knowledge base
├── app/            # Customer-facing TF-IDF retrieval over the knowledge base
└── tests/          # Source parsing, retrieval, and no-match tests
```

## Run from the repository root

```bash
python 04_generative_ai_llms/training/download_kaggle_data.py
python 04_generative_ai_llms/training/amazon_qa.py
(cd 04_generative_ai_llms && python -m unittest discover -s tests -v)
PORT=7861 python app.py
```

The preparation step writes a deterministic, compressed 20,000-record sample to `04_generative_ai_llms/app/artifacts/product_qa.csv.gz`, which is included for app use. Raw data stays in ignored `data/kaggle/`.

## Data and method

- **Source:** [Amazon Top Cell Phones and Accessories Q&A](https://www.kaggle.com/datasets/validmodel/amazon-top-cell-phones-and-accessories-qa), Kaggle dataset version 28.
- **License:** CC0: Public Domain (per the Kaggle dataset page).
- **Data:** 85,865 real product Q&A records. Input lines use Python-dictionary syntax and are parsed with `ast.literal_eval`, never `eval`.
- **Method:** hybrid word/phrase TF-IDF, character n-grams, and latent semantic analysis (LSA) retrieval. Character similarity is gated on lexical overlap, and low-relevance queries return an explicit no-match message. Select `lexical` mode to use word/phrase TF-IDF only.
- **Use:** answers are historical community responses, not verified manufacturer specifications. Confirm important product details with the seller.
