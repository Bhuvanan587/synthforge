# Data dictionary

Every generated frame has one row per record and includes:

- `country_code` — the ISO code of the selected country (`IN`, `US`, `CN`, `GB`,
  or `DE`);
- `currency` — the local ISO currency code on categories that use money;
- `data_origin` — always `synthetic`.

Validation runs before a frame is returned. Across all categories it checks:

- the requested number of rows;
- exactly the documented columns, with no missing values;
- a unique ID column;
- the correct `country_code` and `currency` for the selected country;
- `data_origin == "synthetic"` on every row;
- category-specific values, ranges, and cross-field rules.

Dates are ISO `YYYY-MM-DD` strings and are anchored to `AS_OF = 2026-01-01`.
Money is expressed in the selected country's local currency. After validation,
repeated text columns become categorical and integer columns are narrowed to a
smaller dtype. Values and column order are unchanged.

## Country profiles

| Key | Country | Code | Currency | Faker locale | School-year labels |
| --- | --- | --- | --- | --- | --- |
| `india` | India | `IN` | `INR` (₹) | `en_IN` | Class 6–Class 12 |
| `usa` | United States | `US` | `USD` ($) | `en_US` | Grade 6–Grade 12 |
| `china` | China | `CN` | `CNY` (¥) | `zh_CN` | Grade 6–Grade 12 |
| `uk` | United Kingdom | `GB` | `GBP` (£) | `en_GB` | Year 7–Year 13 |
| `germany` | Germany | `DE` | `EUR` (€) | `de_DE` | Grade 6–Grade 12 |

Country profiles also choose the city set, payment methods, bank channels,
salary and price scales, healthcare fees, insurance covers, and shipping rates.

## Employees

| Column | Type | Description |
| --- | --- | --- |
| `employee_id` | string | Unique ID such as `EMP00001`. |
| `full_name` | string | Fictional name in the country's locale. |
| `department` | category | Engineering, Sales, Human Resources, Finance, Operations, or Marketing. |
| `job_title` | category | Title that belongs to the department. |
| `experience_years` | integer | Years of experience for the role level. |
| `annual_salary` | integer | Annual pay in the local currency. |
| `joining_date` | string | Date the employee joined, anchored to `AS_OF`. |
| `country_code` | category | Selected ISO country code. |
| `currency` | category | Local ISO currency code. |
| `data_origin` | category | Always `synthetic`. |

Rules: job title must belong to the department; experience is 0–40 years; salary
must fit the country-scaled range derived from 300,000–7,500,000 INR; joining
date cannot be after `AS_OF` and must match experience within about 1.2 years.

## Students

| Column | Type | Description |
| --- | --- | --- |
| `student_id` | string | Unique ID such as `STU00001`. |
| `full_name` | string | Fictional name in the country's locale. |
| `school_year` | category | Country-specific year label. |
| `grade` | category | Letter grade derived from marks. |
| `marks` | integer | Marks out of 100. |
| `attendance_percentage` | float | Attendance from 50 to 100. |
| `country_code` | category | Selected ISO country code. |
| `data_origin` | category | Always `synthetic`. |

Rules: marks and attendance are 0–100; grade must equal the band for the marks
(A ≥ 85, B ≥ 70, C ≥ 55, D ≥ 40, otherwise F). Marks trend upward with
attendance. Students do not include a currency column because the category has
no money fields.

## E-commerce

| Column | Type | Description |
| --- | --- | --- |
| `order_id` | string | Unique ID such as `ORD00001`. |
| `product` | category | Product from the local catalog. |
| `quantity` | integer | Units ordered. |
| `unit_price` | integer | Catalog price in the local currency. |
| `payment_method` | category | Country-specific method such as UPI, PayPal, Alipay, or Bank Transfer. |
| `order_status` | category | Delivered, Shipped, Processing, Cancelled, or Returned. |
| `country_code` | category | Selected ISO country code. |
| `currency` | category | Local ISO currency code. |
| `data_origin` | category | Always `synthetic`. |

Rules: unit price must match the product catalog scaled to the country's local
currency; quantity is 1–10; payment method must be allowed for the country;
order status must be an allowed value. Cash-on-delivery and invoice orders
cancel more often, and cheap products are ordered in larger quantities.

## Banking

| Column | Type | Description |
| --- | --- | --- |
| `transaction_id` | string | Unique ID such as `TXN00001`. |
| `customer_name` | string | Fictional name in the country's locale. |
| `account_type` | category | Country-specific type such as Savings, Checking, Current, Salary, or Business. |
| `channel` | category | Country-specific channel such as UPI, Mobile App, ATM, or Online Banking. |
| `transaction_type` | category | Deposit, Withdrawal, or Transfer. |
| `transaction_amount` | integer | Transaction amount in the local currency. |
| `transaction_status` | category | Completed, Pending, or Failed. |
| `transaction_date` | string | Date within the last 730 days. |
| `country_code` | category | Selected ISO country code. |
| `currency` | category | Local ISO currency code. |
| `data_origin` | category | Always `synthetic`. |

Rules: account type, channel, transaction type, and status must be allowed;
amount must fit the country-scaled range derived from 100–2,000,000 INR;
transaction date cannot be after `AS_OF` or older than 730 days. Amounts use a
log-normal distribution, scaled up for current and business accounts, and
status weights differ by channel.

## Healthcare

| Column | Type | Description |
| --- | --- | --- |
| `appointment_id` | string | Unique ID such as `APT00001`. |
| `patient_name` | string | Fictional name in the country's locale. |
| `specialty` | category | Medical specialty such as General Medicine or Cardiology. |
| `visit_type` | category | New, Follow-up, or Emergency. |
| `consultation_fee` | integer | Consultation fee in the local currency. |
| `wait_minutes` | integer | Minutes spent waiting. |
| `appointment_status` | category | Completed, No-show, or Cancelled. |
| `appointment_date` | string | Date within the last 180 days. |
| `country_code` | category | Selected ISO country code. |
| `currency` | category | Local ISO currency code. |
| `data_origin` | category | Always `synthetic`. |

Rules: fee equals the country-scaled specialty fee plus a country-scaled
emergency surcharge; waits are 15–90 minutes for new visits, 5–45 for
follow-ups, and 0–20 for emergencies; the date cannot be after `AS_OF` or older
than 180 days.

## Real Estate

| Column | Type | Description |
| --- | --- | --- |
| `listing_id` | string | Unique ID such as `LST00001`. |
| `city` | category | City from the selected country's market. |
| `property_type` | category | Studio, Apartment, Independent House, or Villa. |
| `bedrooms` | integer | Bedroom count within the range for the property type. |
| `area_sqft` | integer | Area in square feet within the range for the type. |
| `listing_price` | integer | Listing price in the local currency, rounded to 10,000. |
| `furnishing` | category | Unfurnished, Semi-furnished, or Furnished. |
| `listing_status` | category | Active, Sold, or Withdrawn. |
| `listing_date` | string | Date within the last 365 days. |
| `country_code` | category | Selected ISO country code. |
| `currency` | category | Local ISO currency code. |
| `data_origin` | category | Always `synthetic`. |

Rules: city must belong to the selected country; area and bedrooms must fit the
property type; price must be consistent with the local city price per square
foot, area, bedrooms, and the generator's ±10% spread; the date cannot be after
`AS_OF` or older than 365 days.

## Logistics

| Column | Type | Description |
| --- | --- | --- |
| `shipment_id` | string | Unique ID such as `SHP00001`. |
| `carrier` | category | SwiftLane, NorthStar Freight, MetroCargo, or SkyBridge. |
| `origin_city` | category | Origin city from the selected country. |
| `destination_city` | category | Destination city, different from the origin. |
| `service_level` | category | Standard, Express, or Same Day. |
| `weight_kg` | float | Shipment weight from 0.1 to 50 kg. |
| `distance_km` | float | Great-circle distance from city coordinates. |
| `shipping_cost` | integer | Cost in the local currency from carrier rates, weight, distance, and service. |
| `delivery_status` | category | Delivered, In Transit, Delayed, or Returned. |
| `shipment_date` | string | Date within the last 60 days. |
| `country_code` | category | Selected ISO country code. |
| `currency` | category | Local ISO currency code. |
| `data_origin` | category | Always `synthetic`. |

Rules: origin and destination must belong to the selected country and differ;
weight is 0.1–50 kg; distance must match the city pair; shipping cost must match
the carrier, service level, weight, distance, and country scale; the date cannot
be after `AS_OF` or older than 60 days.

## Insurance

| Column | Type | Description |
| --- | --- | --- |
| `policy_id` | string | Unique ID such as `POL00001`. |
| `holder_name` | string | Fictional name in the country's locale. |
| `policy_type` | category | Health, Life, Motor, or Home. |
| `coverage_amount` | integer | Coverage amount in the local currency. |
| `annual_premium` | integer | Annual premium in the local currency. |
| `risk_score` | integer | Risk score from 1 to 100. |
| `policy_status` | category | Active, Lapsed, Cancelled, or Matured. |
| `start_date` | string | Start date within the last 3,650 days. |
| `country_code` | category | Selected ISO country code. |
| `currency` | category | Local ISO currency code. |
| `data_origin` | category | Always `synthetic`. |

Rules: coverage must fit the country-scaled bounds for the policy type; risk
score is 1–100; premium must match the policy type, coverage, risk score, and
country scale; status must be allowed; the start date cannot be after `AS_OF` or
older than 3,650 days.
