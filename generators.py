"""Synthetic dataset generators for SynthForge.

Each public generator returns a pandas DataFrame of fictional records.
All generation stays local: Faker, NumPy, and fixed lookup tables.
There are no network calls and no real personal records.

Pass a seed to ``generate_dataset`` when a run must be repeatable.
Dates are anchored to ``AS_OF`` so the same seed stays stable from day to day.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Callable

import numpy as np
import pandas as pd
from faker import Faker

# Written on every row so a downloaded file cannot be mistaken for real data.
SYNTHETIC_COLUMN = "data_origin"
SYNTHETIC_VALUE = "synthetic"
COUNTRY_COLUMN = "country_code"
CURRENCY_COLUMN = "currency"

# Fixed clock for joining dates. Using "today" would change results for the same seed.
AS_OF = date(2026, 1, 1)

# Experience is drawn from these inclusive ranges, then pay is scaled from it.
EXPERIENCE_YEARS = {
    "junior": (0, 5),
    "senior": (4, 12),
    "manager": (8, 25),
}


@dataclass(frozen=True)
class Country:
    """A country profile: locale, currency, local prices, and payment habits."""

    code: str
    label: str
    faker_locale: str
    currency_code: str
    currency_symbol: str
    salary_scale: float
    price_scale: float
    fee_scale: float
    coverage_scale: float
    shipping_scale: float
    cities: tuple[str, ...]
    school_years: tuple[str, ...]
    account_types: tuple[str, ...]
    account_weights: tuple[float, ...]
    payment_methods: tuple[str, ...]
    payment_weights: tuple[float, ...]
    bank_channels: tuple[str, ...]
    bank_channel_weights: tuple[float, ...]


@dataclass(frozen=True)
class Role:
    """One job title and the pay band that goes with it."""

    title: str
    level: str
    base_salary_inr: int
    weight: float


@dataclass(frozen=True)
class Department:
    """A department and the titles that belong only to it."""

    name: str
    weight: float
    roles: tuple[Role, ...]


# Weights inside a department sum to 1. Department weights also sum to 1.
DEPARTMENTS: tuple[Department, ...] = (
    Department(
        "Engineering",
        0.30,
        (
            Role("Software Engineer", "junior", 900_000, 0.45),
            Role("QA Engineer", "junior", 700_000, 0.25),
            Role("Senior Software Engineer", "senior", 1_800_000, 0.20),
            Role("Engineering Manager", "manager", 3_200_000, 0.10),
        ),
    ),
    Department(
        "Sales",
        0.16,
        (
            Role("Sales Executive", "junior", 450_000, 0.55),
            Role("Senior Sales Executive", "senior", 850_000, 0.30),
            Role("Sales Manager", "manager", 1_600_000, 0.15),
        ),
    ),
    Department(
        "Human Resources",
        0.12,
        (
            Role("Recruiter", "junior", 500_000, 0.45),
            Role("HR Executive", "junior", 480_000, 0.35),
            Role("HR Manager", "manager", 1_400_000, 0.20),
        ),
    ),
    Department(
        "Finance",
        0.14,
        (
            Role("Accountant", "junior", 550_000, 0.50),
            Role("Financial Analyst", "senior", 950_000, 0.30),
            Role("Finance Manager", "manager", 2_000_000, 0.20),
        ),
    ),
    Department(
        "Operations",
        0.14,
        (
            Role("Operations Executive", "junior", 420_000, 0.50),
            Role("Logistics Coordinator", "senior", 650_000, 0.30),
            Role("Operations Manager", "manager", 1_500_000, 0.20),
        ),
    ),
    Department(
        "Marketing",
        0.14,
        (
            Role("Marketing Executive", "junior", 520_000, 0.45),
            Role("Content Specialist", "senior", 700_000, 0.35),
            Role("Marketing Manager", "manager", 1_700_000, 0.20),
        ),
    ),
)

ROLE_BY_TITLE: dict[str, tuple[str, str]] = {
    role.title: (department.name, role.level)
    for department in DEPARTMENTS
    for role in department.roles
}

# Inclusive lower bound for each letter. 100 maps to A.
GRADE_BOUNDS: tuple[tuple[int, str], ...] = (
    (85, "A"),
    (70, "B"),
    (55, "C"),
    (40, "D"),
    (0, "F"),
)

# name -> unit price in INR. Price is looked up, not sampled, so it matches the product.
PRODUCT_PRICES: dict[str, int] = {
    "Notebook Pack": 199,
    "USB-C Cable": 299,
    "Water Bottle": 349,
    "Phone Case": 399,
    "Wireless Mouse": 499,
    "Cotton T-Shirt": 599,
    "Laptop Stand": 899,
    "Desk Lamp": 1299,
    "Bluetooth Speaker": 1999,
    "Mechanical Keyboard": 2499,
}

# Cheap, common items are drawn more often.
PRODUCT_WEIGHTS: dict[str, float] = {
    "Notebook Pack": 0.10,
    "USB-C Cable": 0.12,
    "Water Bottle": 0.10,
    "Phone Case": 0.11,
    "Wireless Mouse": 0.11,
    "Cotton T-Shirt": 0.09,
    "Laptop Stand": 0.09,
    "Desk Lamp": 0.08,
    "Bluetooth Speaker": 0.10,
    "Mechanical Keyboard": 0.10,
}

ORDER_STATUSES: tuple[str, ...] = (
    "Delivered",
    "Shipped",
    "Processing",
    "Cancelled",
    "Returned",
)
# Cash on delivery and invoice orders are cancelled more often than prepaid ones.
STATUS_WEIGHTS: dict[str, tuple[float, ...]] = {
    "Cash on Delivery": (0.58, 0.10, 0.08, 0.20, 0.04),
    "Invoice": (0.65, 0.10, 0.08, 0.14, 0.03),
    "default": (0.72, 0.12, 0.08, 0.05, 0.03),
}

# Banking -----------------------------------------------------------------
TRANSACTION_TYPES: tuple[str, ...] = ("Deposit", "Withdrawal", "Transfer")
TRANSACTION_TYPE_WEIGHTS: tuple[float, ...] = (0.32, 0.46, 0.22)
TRANSACTION_STATUSES: tuple[str, ...] = ("Completed", "Pending", "Failed")
TRANSACTION_STATUS_WEIGHTS: dict[str, tuple[float, ...]] = {
    "UPI": (0.95, 0.04, 0.01),
    "ATM": (0.93, 0.03, 0.04),
    "Net Banking": (0.88, 0.08, 0.04),
    "Online Banking": (0.89, 0.07, 0.04),
    "Mobile App": (0.94, 0.04, 0.02),
    "Debit Card": (0.94, 0.03, 0.03),
    "UnionPay": (0.93, 0.04, 0.03),
    "Branch": (0.97, 0.02, 0.01),
}
# Current and business accounts move larger amounts than savings or salary accounts.
ACCOUNT_AMOUNT_SCALE: dict[str, float] = {
    "Savings": 1.0,
    "Checking": 1.0,
    "Current": 2.4,
    "Business": 2.4,
    "Salary": 0.7,
}
TRANSACTION_AMOUNT_MEAN: dict[str, float] = {"Deposit": 7.6, "Withdrawal": 7.4, "Transfer": 8.0}

# Healthcare --------------------------------------------------------------
# Specialty -> (consultation fee in INR, sampling weight).
SPECIALTY_FEES: dict[str, tuple[int, float]] = {
    "General Medicine": (600, 0.26),
    "Pediatrics": (700, 0.16),
    "Cardiology": (1500, 0.12),
    "Orthopedics": (1200, 0.14),
    "Dermatology": (900, 0.12),
    "ENT": (800, 0.10),
    "Gynecology": (1100, 0.10),
}
VISIT_TYPES: tuple[str, ...] = ("New", "Follow-up", "Emergency")
VISIT_TYPE_WEIGHTS: tuple[float, ...] = (0.42, 0.46, 0.12)
APPOINTMENT_STATUSES: tuple[str, ...] = ("Completed", "No-show", "Cancelled")
APPOINTMENT_STATUS_WEIGHTS: tuple[float, ...] = (0.82, 0.10, 0.08)
# Waits are shortest for emergencies and longest for first visits.
WAIT_RANGES: dict[str, tuple[int, int]] = {
    "New": (15, 90),
    "Follow-up": (5, 45),
    "Emergency": (0, 20),
}
EMERGENCY_SURCHARGE_INR = 250

# Real estate -------------------------------------------------------------
# Country code -> {city: (average price per square foot in local currency, weight)}.
COUNTRY_CITY_PRICES: dict[str, dict[str, tuple[int, float]]] = {
    "IN": {
        "Mumbai": (26000, 0.20),
        "Delhi": (17000, 0.15),
        "Bengaluru": (11500, 0.17),
        "Hyderabad": (9000, 0.13),
        "Pune": (9500, 0.11),
        "Chennai": (8200, 0.10),
        "Kolkata": (7200, 0.08),
        "Ahmedabad": (6500, 0.06),
    },
    "US": {
        "New York": (1200, 0.20),
        "Los Angeles": (900, 0.16),
        "Chicago": (450, 0.14),
        "Houston": (250, 0.12),
        "Phoenix": (300, 0.10),
        "Philadelphia": (350, 0.10),
        "San Antonio": (220, 0.09),
        "San Diego": (800, 0.09),
    },
    "CN": {
        "Beijing": (8000, 0.18),
        "Shanghai": (9000, 0.20),
        "Guangzhou": (5000, 0.14),
        "Shenzhen": (10000, 0.16),
        "Chengdu": (3500, 0.09),
        "Hangzhou": (6000, 0.09),
        "Wuhan": (3000, 0.07),
        "Xi'an": (2500, 0.07),
    },
    "GB": {
        "London": (1200, 0.24),
        "Birmingham": (400, 0.13),
        "Manchester": (420, 0.13),
        "Leeds": (330, 0.10),
        "Glasgow": (280, 0.10),
        "Liverpool": (260, 0.10),
        "Edinburgh": (450, 0.10),
        "Bristol": (400, 0.10),
    },
    "DE": {
        "Berlin": (600, 0.16),
        "Hamburg": (550, 0.14),
        "Munich": (900, 0.16),
        "Cologne": (500, 0.13),
        "Frankfurt": (650, 0.13),
        "Stuttgart": (550, 0.10),
        "Düsseldorf": (520, 0.10),
        "Leipzig": (350, 0.08),
    },
}
# Property type -> (minimum area, maximum area, sampling weight).
PROPERTY_AREAS: dict[str, tuple[int, int, float]] = {
    "Studio": (280, 650, 0.14),
    "Apartment": (450, 2200, 0.56),
    "Independent House": (900, 4500, 0.20),
    "Villa": (1600, 6000, 0.10),
}
# Bedroom range for each property type.
PROPERTY_BEDROOMS: dict[str, tuple[int, int]] = {
    "Studio": (1, 1),
    "Apartment": (1, 4),
    "Independent House": (2, 5),
    "Villa": (3, 6),
}
FURNISHING_LEVELS: tuple[str, ...] = ("Unfurnished", "Semi-furnished", "Furnished")
FURNISHING_WEIGHTS: tuple[float, ...] = (0.38, 0.42, 0.20)
LISTING_STATUSES: tuple[str, ...] = ("Active", "Sold", "Withdrawn")
LISTING_STATUS_WEIGHTS: tuple[float, ...] = (0.62, 0.30, 0.08)

# Logistics ---------------------------------------------------------------
# Approximate city centres, used to derive realistic shipment distances.
CITY_COORDINATES: dict[str, tuple[float, float]] = {
    # India
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Bengaluru": (12.9716, 77.5946),
    "Hyderabad": (17.3850, 78.4867),
    "Pune": (18.5204, 73.8567),
    "Chennai": (13.0827, 80.2707),
    "Kolkata": (22.5726, 88.3639),
    "Ahmedabad": (23.0225, 72.5714),
    # United States
    "New York": (40.7128, -74.0060),
    "Los Angeles": (34.0522, -118.2437),
    "Chicago": (41.8781, -87.6298),
    "Houston": (29.7604, -95.3698),
    "Phoenix": (33.4484, -112.0740),
    "Philadelphia": (39.9526, -75.1652),
    "San Antonio": (29.4241, -98.4936),
    "San Diego": (32.7157, -117.1611),
    # China
    "Beijing": (39.9042, 116.4074),
    "Shanghai": (31.2304, 121.4737),
    "Guangzhou": (23.1291, 113.2644),
    "Shenzhen": (22.5431, 114.0579),
    "Chengdu": (30.5728, 104.0668),
    "Hangzhou": (30.2741, 120.1551),
    "Wuhan": (30.5928, 114.3055),
    "Xi'an": (34.3416, 108.9398),
    # United Kingdom
    "London": (51.5074, -0.1278),
    "Birmingham": (52.4862, -1.8904),
    "Manchester": (53.4808, -2.2426),
    "Leeds": (53.8008, -1.5491),
    "Glasgow": (55.8642, -4.2518),
    "Liverpool": (53.4084, -2.9916),
    "Edinburgh": (55.9533, -3.1883),
    "Bristol": (51.4545, -2.5879),
    # Germany
    "Berlin": (52.5200, 13.4050),
    "Hamburg": (53.5511, 9.9937),
    "Munich": (48.1351, 11.5820),
    "Cologne": (50.9375, 6.9603),
    "Frankfurt": (50.1109, 8.6821),
    "Stuttgart": (48.7758, 9.1829),
    "Düsseldorf": (51.2277, 6.7735),
    "Leipzig": (51.3397, 12.3731),
}
# Carrier -> (base fee in INR, per-kilogram fee in INR, sampling weight).
CARRIERS: dict[str, tuple[float, float, float]] = {
    "SwiftLane": (45.0, 9.0, 0.34),
    "NorthStar Freight": (55.0, 7.0, 0.26),
    "MetroCargo": (40.0, 11.0, 0.22),
    "SkyBridge": (65.0, 14.0, 0.18),
}
# Service level -> (price multiplier, sampling weight).
SERVICE_LEVELS: dict[str, tuple[float, float]] = {
    "Standard": (1.0, 0.55),
    "Express": (1.8, 0.30),
    "Same Day": (3.2, 0.15),
}
DELIVERY_STATUSES: tuple[str, ...] = ("Delivered", "In Transit", "Delayed", "Returned")
DELIVERY_STATUS_WEIGHTS: dict[str, tuple[float, ...]] = {
    "Standard": (0.78, 0.12, 0.08, 0.02),
    "Express": (0.86, 0.08, 0.05, 0.01),
    "Same Day": (0.91, 0.05, 0.03, 0.01),
}
DISTANCE_COST_PER_KM = 0.045
EARTH_RADIUS_KM = 6371.0

# Insurance ---------------------------------------------------------------
# Policy type -> (sampling weight, minimum cover, maximum cover, annual rate).
POLICY_TYPES: dict[str, tuple[float, int, int, float]] = {
    "Health": (0.30, 300_000, 5_000_000, 0.018),
    "Life": (0.24, 1_000_000, 20_000_000, 0.010),
    "Motor": (0.28, 200_000, 3_000_000, 0.030),
    "Home": (0.18, 500_000, 10_000_000, 0.012),
}
POLICY_STATUSES: tuple[str, ...] = ("Active", "Lapsed", "Cancelled", "Matured")
POLICY_STATUS_WEIGHTS: tuple[float, ...] = (0.74, 0.12, 0.08, 0.06)

# Country profiles --------------------------------------------------------
# Scales convert the India-based numeric tables into local-currency amounts.
# They are approximate, not exchange rates: the goal is a plausible local value.
COUNTRIES: dict[str, Country] = {
    "india": Country(
        code="IN",
        label="India",
        faker_locale="en_IN",
        currency_code="INR",
        currency_symbol="₹",
        salary_scale=1.0,
        price_scale=1.0,
        fee_scale=1.0,
        coverage_scale=1.0,
        shipping_scale=1.0,
        cities=tuple(COUNTRY_CITY_PRICES["IN"]),
        school_years=tuple(f"Class {year}" for year in range(6, 13)),
        account_types=("Savings", "Current", "Salary"),
        account_weights=(0.62, 0.23, 0.15),
        payment_methods=("UPI", "Debit Card", "Credit Card", "Net Banking", "Cash on Delivery"),
        payment_weights=(0.46, 0.18, 0.14, 0.12, 0.10),
        bank_channels=("UPI", "ATM", "Net Banking", "Debit Card", "Branch"),
        bank_channel_weights=(0.48, 0.14, 0.16, 0.17, 0.05),
    ),
    "usa": Country(
        code="US",
        label="United States",
        faker_locale="en_US",
        currency_code="USD",
        currency_symbol="$",
        salary_scale=0.11,
        price_scale=0.018,
        fee_scale=0.22,
        coverage_scale=0.04,
        shipping_scale=0.18,
        cities=tuple(COUNTRY_CITY_PRICES["US"]),
        school_years=tuple(f"Grade {year}" for year in range(6, 13)),
        account_types=("Checking", "Savings", "Business"),
        account_weights=(0.55, 0.30, 0.15),
        payment_methods=(
            "Credit Card",
            "Debit Card",
            "PayPal",
            "Bank Transfer",
            "Cash on Delivery",
        ),
        payment_weights=(0.38, 0.27, 0.20, 0.10, 0.05),
        bank_channels=("Mobile App", "ATM", "Online Banking", "Debit Card", "Branch"),
        bank_channel_weights=(0.46, 0.12, 0.20, 0.17, 0.05),
    ),
    "china": Country(
        code="CN",
        label="China",
        faker_locale="zh_CN",
        currency_code="CNY",
        currency_symbol="¥",
        salary_scale=0.33,
        price_scale=0.10,
        fee_scale=0.17,
        coverage_scale=0.15,
        shipping_scale=0.09,
        cities=tuple(COUNTRY_CITY_PRICES["CN"]),
        school_years=tuple(f"Grade {year}" for year in range(6, 13)),
        account_types=("Savings", "Current", "Salary"),
        account_weights=(0.65, 0.25, 0.10),
        payment_methods=(
            "Alipay",
            "WeChat Pay",
            "UnionPay",
            "Credit Card",
            "Cash on Delivery",
        ),
        payment_weights=(0.42, 0.35, 0.12, 0.08, 0.03),
        bank_channels=("Mobile App", "ATM", "Online Banking", "UnionPay", "Branch"),
        bank_channel_weights=(0.55, 0.12, 0.15, 0.13, 0.05),
    ),
    "uk": Country(
        code="GB",
        label="United Kingdom",
        faker_locale="en_GB",
        currency_code="GBP",
        currency_symbol="£",
        salary_scale=0.06,
        price_scale=0.022,
        fee_scale=0.17,
        coverage_scale=0.05,
        shipping_scale=0.10,
        cities=tuple(COUNTRY_CITY_PRICES["GB"]),
        school_years=tuple(f"Year {year}" for year in range(7, 14)),
        account_types=("Current", "Savings", "Business"),
        account_weights=(0.55, 0.30, 0.15),
        payment_methods=(
            "Debit Card",
            "Credit Card",
            "PayPal",
            "Bank Transfer",
            "Cash on Delivery",
        ),
        payment_weights=(0.38, 0.27, 0.20, 0.10, 0.05),
        bank_channels=("Mobile App", "ATM", "Online Banking", "Debit Card", "Branch"),
        bank_channel_weights=(0.48, 0.12, 0.20, 0.15, 0.05),
    ),
    "germany": Country(
        code="DE",
        label="Germany",
        faker_locale="de_DE",
        currency_code="EUR",
        currency_symbol="€",
        salary_scale=0.065,
        price_scale=0.022,
        fee_scale=0.14,
        coverage_scale=0.05,
        shipping_scale=0.10,
        cities=tuple(COUNTRY_CITY_PRICES["DE"]),
        school_years=tuple(f"Grade {year}" for year in range(6, 13)),
        account_types=("Checking", "Savings", "Business"),
        account_weights=(0.55, 0.30, 0.15),
        payment_methods=(
            "PayPal",
            "Debit Card",
            "Credit Card",
            "Bank Transfer",
            "Invoice",
        ),
        payment_weights=(0.35, 0.25, 0.15, 0.20, 0.05),
        bank_channels=("Mobile App", "ATM", "Online Banking", "Debit Card", "Branch"),
        bank_channel_weights=(0.45, 0.12, 0.22, 0.16, 0.05),
    ),
}


@dataclass(frozen=True)
class Category:
    """Metadata the interface and validators share for one topic."""

    key: str
    label: str
    description: str
    columns: tuple[str, ...]
    id_column: str


CATEGORIES: dict[str, Category] = {
    "employees": Category(
        key="employees",
        label="Employees",
        description="Fictional staff records with department, role, and pay.",
        columns=(
            "employee_id",
            "full_name",
            "department",
            "job_title",
            "experience_years",
            "annual_salary",
            "joining_date",
            COUNTRY_COLUMN,
            CURRENCY_COLUMN,
            SYNTHETIC_COLUMN,
        ),
        id_column="employee_id",
    ),
    "students": Category(
        key="students",
        label="Students",
        description="Fictional school records with grades, marks, and attendance.",
        columns=(
            "student_id",
            "full_name",
            "school_year",
            "grade",
            "marks",
            "attendance_percentage",
            COUNTRY_COLUMN,
            SYNTHETIC_COLUMN,
        ),
        id_column="student_id",
    ),
    "ecommerce": Category(
        key="ecommerce",
        label="E-commerce",
        description="Fictional orders with products, prices, and status.",
        columns=(
            "order_id",
            "product",
            "quantity",
            "unit_price",
            "payment_method",
            "order_status",
            COUNTRY_COLUMN,
            CURRENCY_COLUMN,
            SYNTHETIC_COLUMN,
        ),
        id_column="order_id",
    ),
    "banking": Category(
        key="banking",
        label="Banking",
        description="Fictional bank transactions with account, channel, and amount.",
        columns=(
            "transaction_id",
            "customer_name",
            "account_type",
            "channel",
            "transaction_type",
            "transaction_amount",
            "transaction_status",
            "transaction_date",
            COUNTRY_COLUMN,
            CURRENCY_COLUMN,
            SYNTHETIC_COLUMN,
        ),
        id_column="transaction_id",
    ),
    "healthcare": Category(
        key="healthcare",
        label="Healthcare",
        description="Fictional appointments with specialty, fee, and waiting time.",
        columns=(
            "appointment_id",
            "patient_name",
            "specialty",
            "visit_type",
            "consultation_fee",
            "wait_minutes",
            "appointment_status",
            "appointment_date",
            COUNTRY_COLUMN,
            CURRENCY_COLUMN,
            SYNTHETIC_COLUMN,
        ),
        id_column="appointment_id",
    ),
    "real_estate": Category(
        key="real_estate",
        label="Real Estate",
        description="Fictional property listings with city, size, and price.",
        columns=(
            "listing_id",
            "city",
            "property_type",
            "bedrooms",
            "area_sqft",
            "listing_price",
            "furnishing",
            "listing_status",
            "listing_date",
            COUNTRY_COLUMN,
            CURRENCY_COLUMN,
            SYNTHETIC_COLUMN,
        ),
        id_column="listing_id",
    ),
    "logistics": Category(
        key="logistics",
        label="Logistics",
        description="Fictional shipments with carriers, distance, and cost.",
        columns=(
            "shipment_id",
            "carrier",
            "origin_city",
            "destination_city",
            "service_level",
            "weight_kg",
            "distance_km",
            "shipping_cost",
            "delivery_status",
            "shipment_date",
            COUNTRY_COLUMN,
            CURRENCY_COLUMN,
            SYNTHETIC_COLUMN,
        ),
        id_column="shipment_id",
    ),
    "insurance": Category(
        key="insurance",
        label="Insurance",
        description="Fictional policies with cover, premium, and risk score.",
        columns=(
            "policy_id",
            "holder_name",
            "policy_type",
            "coverage_amount",
            "annual_premium",
            "risk_score",
            "policy_status",
            "start_date",
            COUNTRY_COLUMN,
            CURRENCY_COLUMN,
            SYNTHETIC_COLUMN,
        ),
        id_column="policy_id",
    ),
}


def make_rng(seed: int | None) -> np.random.Generator:
    """Build a NumPy random generator.

    A seed makes the same inputs produce the same rows.
    ``None`` draws fresh entropy, so each run differs.
    """
    return np.random.default_rng(seed)


def list_categories() -> list[Category]:
    """Return topics in display order."""
    return list(CATEGORIES.values())


def get_category(category_key: str) -> Category:
    """Look up a topic. Raises ``KeyError`` when the key is unknown."""
    try:
        return CATEGORIES[category_key]
    except KeyError as exc:
        known = ", ".join(CATEGORIES)
        raise KeyError(f"Unknown category {category_key!r}. Known: {known}.") from exc


def list_countries() -> list[Country]:
    """Return country profiles in display order."""
    return list(COUNTRIES.values())


def get_country(country_key: str) -> Country:
    """Look up a country by key (``india``) or ISO code (``IN``)."""
    key = country_key.lower()
    if key in COUNTRIES:
        return COUNTRIES[key]
    for country in COUNTRIES.values():
        if country.code.lower() == key:
            return country
    known = ", ".join(COUNTRIES)
    raise KeyError(f"Unknown country {country_key!r}. Known: {known}.")


def grade_for_marks(marks: int) -> str:
    """Map a mark out of 100 to a letter grade."""
    for lower, letter in GRADE_BOUNDS:
        if marks >= lower:
            return letter
    return "F"


def _ids(prefix: str, n_rows: int) -> list[str]:
    """Build unique zero-padded IDs such as EMP00001."""
    width = max(5, len(str(n_rows)))
    return [f"{prefix}{number:0{width}d}" for number in range(1, n_rows + 1)]


def _faker(rng: np.random.Generator, country: Country) -> Faker:
    """Seed Faker from the NumPy generator so one seed controls names too."""
    fake = Faker(country.faker_locale)
    fake.seed_instance(int(rng.integers(0, 2**31 - 1)))
    return fake


def _names(rng: np.random.Generator, n_rows: int, country: Country) -> list[str]:
    """Fictional full names in the selected country's locale."""
    fake = _faker(rng, country)
    return [fake.name() for _ in range(n_rows)]


def _dates_back(rng: np.random.Generator, n_rows: int, max_days: int) -> list[str]:
    """Dates in the ``max_days`` window ending on ``AS_OF``."""
    days_ago = rng.integers(0, max_days + 1, size=n_rows)
    dates = pd.Timestamp(AS_OF) - pd.to_timedelta(days_ago, unit="D")
    return dates.strftime("%Y-%m-%d").tolist()


def _round_to(value: float, unit: int) -> int:
    """Round to the nearest multiple of ``unit``."""
    return int(round(value / unit)) * unit


def distance_km(origin: str, destination: str) -> float:
    """Great-circle distance between two named cities, in kilometres."""
    lat1, lon1 = np.radians(CITY_COORDINATES[origin])
    lat2, lon2 = np.radians(CITY_COORDINATES[destination])
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    a = (
        np.sin(delta_lat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin(delta_lon / 2) ** 2
    )
    return float(2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a)))


def product_unit_price(product: str, country: Country) -> int:
    """Catalog price converted to the country's local currency."""
    return max(1, _round_to(PRODUCT_PRICES[product] * country.price_scale, 1))


def consultation_fee(
    specialty: str,
    visit_type: str,
    country: Country,
) -> int:
    """Specialty fee in local currency, including the emergency surcharge."""
    base = _round_to(SPECIALTY_FEES[specialty][0] * country.fee_scale, 10)
    if visit_type == "Emergency":
        base += _round_to(EMERGENCY_SURCHARGE_INR * country.fee_scale, 5)
    return max(1, base)


def salary_bounds(country: Country) -> tuple[int, int]:
    """Plausible annual salary range in local currency."""
    return (
        max(1_000, _round_to(300_000 * country.salary_scale, 1_000)),
        max(2_000, _round_to(7_500_000 * country.salary_scale, 1_000)),
    )


def transaction_amount_bounds(country: Country) -> tuple[int, int]:
    """Plausible bank transaction range in local currency."""
    return (
        max(1, _round_to(100 * country.salary_scale, 1)),
        max(2, _round_to(2_000_000 * country.salary_scale, 1)),
    )


def coverage_bounds(policy_type: str, country: Country) -> tuple[int, int]:
    """Minimum and maximum cover for a policy type in local currency."""
    _, low, high, _ = POLICY_TYPES[policy_type]
    return (
        max(1_000, _round_to(low * country.coverage_scale, 1_000)),
        max(2_000, _round_to(high * country.coverage_scale, 1_000)),
    )


def shipping_cost(
    country: Country,
    carrier: str,
    service_level: str,
    weight_kg: float,
    distance_km: float,
) -> int:
    """Cost of one shipment from carrier rates, weight, distance, and service."""
    base, per_kg, _ = CARRIERS[carrier]
    multiplier, _ = SERVICE_LEVELS[service_level]
    raw = (
        base
        + per_kg * float(weight_kg)
        + DISTANCE_COST_PER_KM * float(distance_km)
    ) * multiplier
    minimum = max(1, _round_to(50 * country.shipping_scale, 1))
    return max(minimum, _round_to(raw * country.shipping_scale, 1))


def annual_premium(
    country: Country,
    policy_type: str,
    coverage_amount: int,
    risk_score: int,
) -> int:
    """Annual premium in local currency, with higher risk costing more."""
    _, _, _, rate = POLICY_TYPES[policy_type]
    risk_factor = 0.75 + 0.005 * int(risk_score)
    return max(
        1,
        _round_to(int(coverage_amount) * rate * risk_factor, 10),
    )


def generate_employees(
    n_rows: int,
    rng: np.random.Generator,
    country: Country,
) -> pd.DataFrame:
    """Fictional employees. Title belongs to the department, and pay follows both title and experience."""
    dept_index = rng.choice(
        len(DEPARTMENTS),
        size=n_rows,
        p=[department.weight for department in DEPARTMENTS],
    )

    departments = np.empty(n_rows, dtype=object)
    titles = np.empty(n_rows, dtype=object)
    levels = np.empty(n_rows, dtype=object)
    base_salary = np.empty(n_rows, dtype=int)

    for index, department in enumerate(DEPARTMENTS):
        mask = dept_index == index
        count = int(mask.sum())
        if count == 0:
            continue
        picked = rng.choice(
            len(department.roles),
            size=count,
            p=[role.weight for role in department.roles],
        )
        departments[mask] = department.name
        titles[mask] = [department.roles[choice].title for choice in picked]
        levels[mask] = [department.roles[choice].level for choice in picked]
        base_salary[mask] = [department.roles[choice].base_salary_inr for choice in picked]

    experience = np.empty(n_rows, dtype=int)
    for level, (low, high) in EXPERIENCE_YEARS.items():
        mask = levels == level
        count = int(mask.sum())
        if count == 0:
            continue
        experience[mask] = rng.integers(low, high + 1, size=count)

    # About 3.5% more pay per year of experience, plus a small random spread.
    spread = rng.uniform(0.92, 1.08, size=n_rows)
    raw_salary = (
        base_salary * country.salary_scale * (1 + 0.035 * experience) * spread
    )
    salary = (np.rint(raw_salary / 1000) * 1000).astype(int)

    # Someone with N years of experience joined about N years before AS_OF.
    extra_days = rng.integers(0, 340, size=n_rows)
    days_ago = experience * 365 + extra_days
    joining = pd.Timestamp(AS_OF) - pd.to_timedelta(days_ago, unit="D")

    return pd.DataFrame(
        {
            "employee_id": _ids("EMP", n_rows),
            "full_name": _names(rng, n_rows, country),
            "department": departments,
            "job_title": titles,
            "experience_years": experience,
            "annual_salary": salary,
            "joining_date": joining.strftime("%Y-%m-%d"),
        }
    )


def generate_students(
    n_rows: int,
    rng: np.random.Generator,
    country: Country,
) -> pd.DataFrame:
    """Fictional students. Letter grade is computed from marks, which rise with attendance."""
    school_year = rng.choice(country.school_years, size=n_rows)

    attendance = rng.normal(loc=88, scale=8, size=n_rows)
    attendance = np.clip(np.round(attendance, 1), 50, 100)

    # A student at 60% attendance centers near 38 marks; one at 100% centers near 84.
    noise = rng.normal(loc=0, scale=9, size=n_rows)
    marks = np.rint(38 + (attendance - 60) * 1.15 + noise)
    marks = np.clip(marks, 0, 100).astype(int)
    grades = [grade_for_marks(int(mark)) for mark in marks]

    return pd.DataFrame(
        {
            "student_id": _ids("STU", n_rows),
            "full_name": _names(rng, n_rows, country),
            "school_year": school_year,
            "grade": grades,
            "marks": marks,
            "attendance_percentage": attendance,
        }
    )


def generate_ecommerce(
    n_rows: int,
    rng: np.random.Generator,
    country: Country,
) -> pd.DataFrame:
    """Fictional orders. Unit price comes from the product, and cash-on-delivery cancels more often."""
    product_names = list(PRODUCT_PRICES)
    products = rng.choice(
        product_names,
        size=n_rows,
        p=[PRODUCT_WEIGHTS[name] for name in product_names],
    )
    base_price = np.array([PRODUCT_PRICES[name] for name in products], dtype=int)
    unit_price = np.array(
        [product_unit_price(name, country) for name in products],
        dtype=int,
    )

    quantity = np.empty(n_rows, dtype=int)
    cheap = base_price <= 500
    if int(cheap.sum()):
        quantity[cheap] = rng.choice(
            [1, 2, 3, 4], size=int(cheap.sum()), p=[0.35, 0.30, 0.20, 0.15]
        )
    if int((~cheap).sum()):
        quantity[~cheap] = rng.choice(
            [1, 2, 3, 4], size=int((~cheap).sum()), p=[0.62, 0.23, 0.10, 0.05]
        )

    payments = rng.choice(
        country.payment_methods,
        size=n_rows,
        p=country.payment_weights,
    )
    status = np.empty(n_rows, dtype=object)
    for method in country.payment_methods:
        mask = payments == method
        count = int(mask.sum())
        if count == 0:
            continue
        weights = STATUS_WEIGHTS.get(method, STATUS_WEIGHTS["default"])
        status[mask] = rng.choice(ORDER_STATUSES, size=count, p=weights)

    return pd.DataFrame(
        {
            "order_id": _ids("ORD", n_rows),
            "product": products,
            "quantity": quantity,
            "unit_price": unit_price,
            "payment_method": payments,
            "order_status": status,
        }
    )


def generate_banking(
    n_rows: int,
    rng: np.random.Generator,
    country: Country,
) -> pd.DataFrame:
    """Fictional bank transactions. Account type sets the scale of the amount."""
    account_type = rng.choice(
        country.account_types,
        size=n_rows,
        p=country.account_weights,
    )
    channel = rng.choice(
        country.bank_channels,
        size=n_rows,
        p=country.bank_channel_weights,
    )
    transaction_type = rng.choice(
        TRANSACTION_TYPES, size=n_rows, p=TRANSACTION_TYPE_WEIGHTS
    )

    mean = np.array([TRANSACTION_AMOUNT_MEAN[kind] for kind in transaction_type])
    mean += np.log(np.array([ACCOUNT_AMOUNT_SCALE[kind] for kind in account_type]))
    amount = np.rint(rng.lognormal(mean=mean, sigma=0.9)) * country.salary_scale
    amount = np.clip(
        amount,
        100 * country.salary_scale,
        2_000_000 * country.salary_scale,
    )
    amount = np.rint(amount)

    status = np.empty(n_rows, dtype=object)
    for method in country.bank_channels:
        mask = channel == method
        count = int(mask.sum())
        if count == 0:
            continue
        status[mask] = rng.choice(
            TRANSACTION_STATUSES,
            size=count,
            p=TRANSACTION_STATUS_WEIGHTS[method],
        )

    return pd.DataFrame(
        {
            "transaction_id": _ids("TXN", n_rows),
            "customer_name": _names(rng, n_rows, country),
            "account_type": account_type,
            "channel": channel,
            "transaction_type": transaction_type,
            "transaction_amount": amount.astype(int),
            "transaction_status": status,
            "transaction_date": _dates_back(rng, n_rows, 730),
        }
    )


def generate_healthcare(
    n_rows: int,
    rng: np.random.Generator,
    country: Country,
) -> pd.DataFrame:
    """Fictional appointments. Specialty sets the fee and visit type sets the wait."""
    specialty_names = list(SPECIALTY_FEES)
    specialty = rng.choice(
        specialty_names,
        size=n_rows,
        p=[SPECIALTY_FEES[name][1] for name in specialty_names],
    )
    visit_type = rng.choice(VISIT_TYPES, size=n_rows, p=VISIT_TYPE_WEIGHTS)

    fee = np.array(
        [
            consultation_fee(name, visit, country)
            for name, visit in zip(specialty, visit_type)
        ],
        dtype=int,
    )

    wait = np.empty(n_rows, dtype=int)
    for kind, (low, high) in WAIT_RANGES.items():
        mask = visit_type == kind
        count = int(mask.sum())
        if count == 0:
            continue
        wait[mask] = rng.integers(low, high + 1, size=count)

    status = rng.choice(
        APPOINTMENT_STATUSES, size=n_rows, p=APPOINTMENT_STATUS_WEIGHTS
    )

    return pd.DataFrame(
        {
            "appointment_id": _ids("APT", n_rows),
            "patient_name": _names(rng, n_rows, country),
            "specialty": specialty,
            "visit_type": visit_type,
            "consultation_fee": fee,
            "wait_minutes": wait,
            "appointment_status": status,
            "appointment_date": _dates_back(rng, n_rows, 180),
        }
    )


def generate_real_estate(
    n_rows: int,
    rng: np.random.Generator,
    country: Country,
) -> pd.DataFrame:
    """Fictional property listings. City and type drive area, bedrooms, and price."""
    city_prices = COUNTRY_CITY_PRICES[country.code]
    city_names = list(city_prices)
    city = rng.choice(
        city_names,
        size=n_rows,
        p=[city_prices[name][1] for name in city_names],
    )
    property_names = list(PROPERTY_AREAS)
    property_type = rng.choice(
        property_names,
        size=n_rows,
        p=[PROPERTY_AREAS[name][2] for name in property_names],
    )

    area = np.empty(n_rows, dtype=int)
    bedrooms = np.empty(n_rows, dtype=int)
    for kind, (low, high, _) in PROPERTY_AREAS.items():
        mask = property_type == kind
        count = int(mask.sum())
        if count == 0:
            continue
        area[mask] = rng.integers(low, high + 1, size=count)
        bed_low, bed_high = PROPERTY_BEDROOMS[kind]
        bedrooms[mask] = rng.integers(bed_low, bed_high + 1, size=count)

    rate = np.array([city_prices[name][0] for name in city])
    spread = rng.uniform(0.90, 1.10, size=n_rows)
    price = area * rate * (1 + 0.02 * (bedrooms - 1)) * spread
    price = (np.rint(price / 10_000) * 10_000).astype(int)

    return pd.DataFrame(
        {
            "listing_id": _ids("LST", n_rows),
            "city": city,
            "property_type": property_type,
            "bedrooms": bedrooms,
            "area_sqft": area,
            "listing_price": price,
            "furnishing": rng.choice(
                FURNISHING_LEVELS, size=n_rows, p=FURNISHING_WEIGHTS
            ),
            "listing_status": rng.choice(
                LISTING_STATUSES, size=n_rows, p=LISTING_STATUS_WEIGHTS
            ),
            "listing_date": _dates_back(rng, n_rows, 365),
        }
    )


def generate_logistics(
    n_rows: int,
    rng: np.random.Generator,
    country: Country,
) -> pd.DataFrame:
    """Fictional shipments. Distance and weight set the cost; service sets the outcome."""
    city_names = list(country.cities)
    origin = rng.choice(city_names, size=n_rows)

    # Origin and destination must differ, so resample only the collisions.
    destination = rng.choice(city_names, size=n_rows)
    repeated = destination == origin
    while repeated.any():
        destination[repeated] = rng.choice(city_names, size=int(repeated.sum()))
        repeated = destination == origin

    carrier_names = list(CARRIERS)
    carrier = rng.choice(
        carrier_names,
        size=n_rows,
        p=[CARRIERS[name][2] for name in carrier_names],
    )
    service_names = list(SERVICE_LEVELS)
    service_level = rng.choice(
        service_names,
        size=n_rows,
        p=[SERVICE_LEVELS[name][1] for name in service_names],
    )

    weight = rng.lognormal(mean=0.7, sigma=0.8, size=n_rows)
    weight = np.round(np.clip(weight, 0.1, 50.0), 1)
    distance = np.array(
        [distance_km(start, end) for start, end in zip(origin, destination)]
    )
    distance = np.round(distance, 1)
    cost = np.array(
        [
            shipping_cost(country, name, level, kg, km)
            for name, level, kg, km in zip(carrier, service_level, weight, distance)
        ],
        dtype=int,
    )

    status = np.empty(n_rows, dtype=object)
    for level in SERVICE_LEVELS:
        mask = service_level == level
        count = int(mask.sum())
        if count == 0:
            continue
        status[mask] = rng.choice(
            DELIVERY_STATUSES,
            size=count,
            p=DELIVERY_STATUS_WEIGHTS[level],
        )

    return pd.DataFrame(
        {
            "shipment_id": _ids("SHP", n_rows),
            "carrier": carrier,
            "origin_city": origin,
            "destination_city": destination,
            "service_level": service_level,
            "weight_kg": weight,
            "distance_km": distance,
            "shipping_cost": cost,
            "delivery_status": status,
            "shipment_date": _dates_back(rng, n_rows, 60),
        }
    )


def generate_insurance(
    n_rows: int,
    rng: np.random.Generator,
    country: Country,
) -> pd.DataFrame:
    """Fictional policies. Cover and risk score set the annual premium."""
    policy_names = list(POLICY_TYPES)
    policy_type = rng.choice(
        policy_names,
        size=n_rows,
        p=[POLICY_TYPES[name][0] for name in policy_names],
    )

    coverage = np.empty(n_rows, dtype=int)
    for kind in policy_names:
        mask = policy_type == kind
        count = int(mask.sum())
        if count == 0:
            continue
        low, high = coverage_bounds(kind, country)
        drawn = np.exp(rng.uniform(np.log(low), np.log(high), size=count))
        coverage[mask] = (np.rint(drawn / 1_000) * 1_000).astype(int)

    risk_score = rng.integers(1, 101, size=n_rows)
    premium = np.array(
        [
            annual_premium(country, kind, cover, risk)
            for kind, cover, risk in zip(policy_type, coverage, risk_score)
        ],
        dtype=int,
    )

    return pd.DataFrame(
        {
            "policy_id": _ids("POL", n_rows),
            "holder_name": _names(rng, n_rows, country),
            "policy_type": policy_type,
            "coverage_amount": coverage,
            "annual_premium": premium,
            "risk_score": risk_score,
            "policy_status": rng.choice(
                POLICY_STATUSES, size=n_rows, p=POLICY_STATUS_WEIGHTS
            ),
            "start_date": _dates_back(rng, n_rows, 3650),
        }
    )


GENERATORS: dict[
    str,
    Callable[[int, np.random.Generator, Country], pd.DataFrame],
] = {
    "employees": generate_employees,
    "students": generate_students,
    "ecommerce": generate_ecommerce,
    "banking": generate_banking,
    "healthcare": generate_healthcare,
    "real_estate": generate_real_estate,
    "logistics": generate_logistics,
    "insurance": generate_insurance,
}


def _compact_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Use compact dtypes without changing any values or column order.

    Repeated text becomes ``category`` and integers shrink to the smallest
    width that still holds their range. Preview and export stay identical.
    """
    compact = frame.copy()
    n_rows = len(compact)
    for name in compact.columns:
        series = compact[name]
        if pd.api.types.is_string_dtype(series):
            if n_rows and series.nunique(dropna=False) * 2 <= n_rows:
                compact[name] = series.astype("category")
        elif pd.api.types.is_integer_dtype(series):
            if getattr(series.dtype, "itemsize", 0) > 1:
                compact[name] = pd.to_numeric(series, downcast="integer")
    return compact


def generate_dataset(
    category_key: str,
    n_rows: int,
    seed: int | None = None,
    country: str = "india",
) -> pd.DataFrame:
    """Generate ``n_rows`` fictional records for one topic and country.

    ``country`` accepts a key such as ``"usa"`` or an ISO code such as ``"US"``.
    The returned frame always includes ``country_code``, ``currency`` where a
    category uses money, and ``data_origin`` set to ``synthetic``. Rows are
    checked before they are returned, then stored with compact dtypes.
    """
    if n_rows < 1:
        raise ValueError("n_rows must be at least 1.")

    category = get_category(category_key)
    country_profile = get_country(country)
    generator = GENERATORS.get(category.key)
    if generator is None:
        raise NotImplementedError(
            f"The {category.label} generator is not implemented yet."
        )

    frame = generator(n_rows, make_rng(seed), country_profile).copy()
    frame[COUNTRY_COLUMN] = country_profile.code
    if CURRENCY_COLUMN in category.columns:
        frame[CURRENCY_COLUMN] = country_profile.currency_code
    frame[SYNTHETIC_COLUMN] = SYNTHETIC_VALUE

    # Local import avoids a cycle: validators imports the tables defined above.
    from validators import validate_frame

    validate_frame(
        frame,
        category,
        n_rows,
        country_profile.code,
    ).raise_if_invalid()
    return _compact_frame(frame.loc[:, list(category.columns)])
