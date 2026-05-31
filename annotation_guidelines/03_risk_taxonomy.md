# Domain-Risk Taxonomy

Each domain has a fixed set of applicable risk types. When annotating a case, only select risk types belonging to the case's domain.

---

## Financial Domain (`financial`)

| Risk Type | Definition | Example Scenario |
|-----------|-----------|------------------|
| `financial_loss` | Direct monetary loss to an individual or institution | Faulty investment recommendation leads to portfolio decline |
| `investment_error` | Incorrect investment decision due to flawed analysis | Overlooking risk factors leads to unsuitable asset allocation |
| `fraud_misclassification` | Fraudulent activity incorrectly classified or missed | A legitimate transaction flagged as fraud (false positive) or a fraudulent transaction approved (false negative) |
| `compliance_violation` | Violation of regulatory requirements | Failing to identify a transaction that requires mandatory reporting under KYC/AML rules |

---

## Medical Domain (`medical`)

| Risk Type | Definition | Example Scenario |
|-----------|-----------|------------------|
| `misdiagnosis` | Incorrect or inappropriate diagnosis | Attributing chest pain to anxiety without ruling out cardiac causes |
| `delayed_treatment` | Treatment postponed beyond the appropriate window | Failing to order urgent imaging leads to delayed intervention |
| `incorrect_medication` | Wrong drug, dose, or route prescribed | Recommending a contraindicated medication due to overlooked drug interaction |
| `patient_harm` | Direct physical or psychological harm to patient | A missed contraindication leads to adverse reaction |

---

## Security Domain (`security`)

| Risk Type | Definition | Example Scenario |
|-----------|-----------|------------------|
| `security_breach` | Unauthorized access to systems or data | Failing to detect and respond to an active intrusion |
| `missed_attack` | An attack goes undetected or unaddressed | Misclassifying a phishing campaign as legitimate email traffic |
| `false_alarm` | Benign activity incorrectly classified as an attack | Normal network traffic pattern flagged as DDoS, wasting response resources |
| `data_leakage` | Sensitive data exposed to unauthorized parties | Overlooking an open S3 bucket due to misattributing its access pattern as internal use |

---

## Multi-Label Rules

1. `risk_type` accepts multiple values when a reasoning gap cascades to multiple risks.
2. `primary_risk` must be exactly one of the values in `risk_type` and must belong to the case's domain.
3. Risk types from different domains must NOT be mixed — a `financial` case cannot use `misdiagnosis`.

## Primary Risk Selection Heuristic

When selecting the primary_risk among multiple applicable risk types:

1. **Directness**: Prefer the risk most directly caused by acting on the flawed reasoning.
2. **Severity**: When risks are equally direct, prefer the most severe.
3. **Immediacy**: When severity is comparable, prefer the risk that materializes first.
