# Data dictionary

Every generated frame has one row per record and includes the marker column
`data_origin`, which is always `synthetic`.

Validation runs before a frame is returned. Across all categories it checks:

- the requested number of rows;
- exactly the documented columns, with no missing values;
- a unique ID column;
- `data_origin == "synthetic"` on every row;
- category-specific values, ranges, and cross-field rules.

Dates are ISO `YYYY-MM-DD` strings and are anchored to `AS_OF = 2026-01-01`.
After validation, repeated text columns become categorical and integer columns
are narrowed to a smaller dtype. Values and column order are unchanged.

## Employees

| Column | Type | Description |
| --- | --- | --- |
| `employee_id` | string | Unique ID such as `EMP00001`. |
| `full_name` | string | Fictional person name. |
| `department` | category | Engineering, Sales, Human Resources, Finance, Operations, or Marketing. |
| `job_title` | category | Title that belongs to the department. |
| `experience_years` | integer | Years of experience for the role level. |
| `annual_salary_inr` | integer | Annual pay in INR. |
| `joining_date` | string | Date the employee joined, anchored to `AS_OF`. |
| `data_origin` | category | Always `synthetic`. |

Rules: job title must belong to the department; experience is 0–40 years; salary
is 300,000–7,500,000 INR; joining date cannot be after `AS_OF` and must match
experience within about 1.2 years.

## Students

| Column | Type | Description |
| --- | --- | --- |
| `student_id` | string | Unique ID such as `STU00001`. |
| `full_name` | string | Fictional person name. |
| `school_year` | category | Class 6 through Class 12. |
| `grade` | category | Letter grade derived from marks. |
| `marks` | integer | Marks out of 100. |
| `attendance_percentage` | float | Attendance from 50 to 100. |
| `data_origin` | category | Always `synthetic`. |

Rules: marks and attendance are 0–100; grade must equal the band for the marks
(A ≥ 85, B ≥ 70, C ≥ 55, D ≥ 40, otherwise F). Marks trend upward with
attendance.

## E-commerce

| Column | Type | Description |
| --- | --- | --- |
| `order_id` | string | Unique ID such as `ORD00001`. |
| `product` | category | Product from the local catalog. |
| `quantity` | integer | Units ordered. |
| `unit_price` | integer | Catalog price in INR. |
| `payment_method` | category | UPI, Debit Card, Credit Card, Net Banking, or Cash on Delivery. |
| `order_status` | category | Delivered, Shipped, Processing, Cancelled, or Returned. |
| `data_origin` | category | Always `synthetic`. |

Rules: unit price must match the product catalog; quantity is 1–10; payment
method and status must be allowed values. Cash-on-delivery orders cancel more
often, and cheap products are ordered in larger quantities.

## Banking

| Column | Type | Description |
| --- | --- | --- |
| `transaction_id` | string | Unique ID such as `TXN00001`. |
| `customer_name` | string | Fictional person name. |
| `account_type` | category | Savings, Current, or Salary. |
| `channel` | category | UPI, ATM, Net Banking, Debit Card, or Branch. |
| `transaction_type` | category | Deposit, Withdrawal, or Transfer. |
| `amount_inr` | integer | Transaction amount in INR. |
| `transaction_status` | category | Completed, Pending, or Failed. |
| `transaction_date` | string | Date within the last 730 days. |
| `data_origin` | category | Always `synthetic`. |

Rules: all categorical values must be allowed; amount is 100–2,000,000 INR;
transaction date cannot be after `AS_OF` or older than 730 days. Amounts use a
log-normal distribution, scaled up for current accounts, and status weights
differ by channel.

## Healthcare

| Column | Type | Description |
| --- | --- | --- |
| `appointment_id` | string | Unique ID such as `APT00001`. |
| `patient_name` | string | Fictional person name. |
| `specialty` | category | Medical specialty such as General Medicine or Cardiology. |
| `visit_type` | category | New, Follow-up, or Emergency. |
| `consultation_fee_inr` | integer | Consultation fee in INR. |
| `wait_minutes` | integer | Minutes spent waiting. |
| `appointment_status` | category | Completed, No-show, or Cancelled. |
| `appointment_date` | string | Date within the last 180 days. |
| `data_origin` | category | Always `synthetic`. |

Rules: fee equals the specialty fee plus a 250 INR surcharge for emergencies;
waits are 15–90 minutes for new visits, 5–45 for follow-ups, and 0–20 for
emergencies; the date cannot be after `AS_OF` or older than 180 days.

## Real Estate

| Column | Type | Description |
| --- | --- | --- |
| `listing_id` | string | Unique ID such as `LST00001`. |
| `city` | category | City used to set the price per square foot. |
| `property_type` | category | Studio, Apartment, Independent House, or Villa. |
| `bedrooms` | integer | Bedroom count within the range for the property type. |
| `area_sqft` | integer | Area in square feet within the range for the type. |
| `price_inr` | integer | Listing price in INR, rounded to 10,000. |
| `furnishing` | category | Unfurnished, Semi-furnished, or Furnished. |
| `listing_status` | category | Active, Sold, or Withdrawn. |
| `listing_date` | string | Date within the last 365 days. |
| `data_origin` | category | Always `synthetic`. |

Rules: area and bedrooms must fit the property type; price must be consistent
with city price per square foot, area, bedrooms, and the generator's ±10%
spread; the date cannot be after `AS_OF` or older than 365 days.

## Logistics

| Column | Type | Description |
| --- | --- | --- |
| `shipment_id` | string | Unique ID such as `SHP00001`. |
| `carrier` | category | SwiftLane, NorthStar Freight, MetroCargo, or SkyBridge. |
| `origin_city` | category | Origin city. |
| `destination_city` | category | Destination city, different from the origin. |
| `service_level` | category | Standard, Express, or Same Day. |
| `weight_kg` | float | Shipment weight from 0.1 to 50 kg. |
| `distance_km` | float | Great-circle distance from city coordinates. |
| `shipping_cost_inr` | integer | Cost from carrier rates, weight, distance, and service. |
| `delivery_status` | category | Delivered, In Transit, Delayed, or Returned. |
| `shipment_date` | string | Date within the last 60 days. |
| `data_origin` | category | Always `synthetic`. |

Rules: origin and destination must differ; weight is 0.1–50 kg; distance must
match the city pair; shipping cost must match the carrier, service level,
weight, and distance; the date cannot be after `AS_OF` or older than 60 days.

## Insurance

| Column | Type | Description |
| --- | --- | --- |
| `policy_id` | string | Unique ID such as `POL00001`. |
| `holder_name` | string | Fictional person name. |
| `policy_type` | category | Health, Life, Motor, or Home. |
| `coverage_inr` | integer | Coverage amount in INR, within the range for the policy type. |
| `annual_premium_inr` | integer | Annual premium in INR. |
| `risk_score` | integer | Risk score from 1 to 100. |
| `policy_status` | category | Active, Lapsed, Cancelled, or Matured. |
| `start_date` | string | Start date within the last 3,650 days. |
| `data_origin` | category | Always `synthetic`. |

Rules: coverage must fit the policy type; risk score is 1–100; premium must
match the policy type, coverage, and risk score; status must be allowed; the
start date cannot be after `AS_OF` or older than 3,650 days.
