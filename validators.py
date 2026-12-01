"""Checks that a generated frame matches its topic contract.

Validators do not invent or repair rows. They report problems so a
generator can be fixed before the interface offers a download.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from generators import (
    ACCOUNT_TYPES,
    APPOINTMENT_STATUSES,
    AS_OF,
    BANK_CHANNELS,
    CARRIERS,
    CITY_COORDINATES,
    CITY_PRICE_PER_SQFT,
    DELIVERY_STATUSES,
    EMERGENCY_SURCHARGE_INR,
    FURNISHING_LEVELS,
    LISTING_STATUSES,
    ORDER_STATUSES,
    PAYMENT_METHODS,
    POLICY_STATUSES,
    POLICY_TYPES,
    PRODUCT_PRICES,
    PROPERTY_AREAS,
    PROPERTY_BEDROOMS,
    ROLE_BY_TITLE,
    SCHOOL_YEARS,
    SERVICE_LEVELS,
    SPECIALTY_FEES,
    SYNTHETIC_COLUMN,
    SYNTHETIC_VALUE,
    TRANSACTION_STATUSES,
    TRANSACTION_TYPES,
    VISIT_TYPES,
    WAIT_RANGES,
    Category,
    annual_premium_inr,
    distance_km,
    grade_for_marks,
    shipping_cost_inr,
)


@dataclass
class ValidationResult:
    """Outcome of checking one DataFrame."""

    ok: bool
    errors: list[str] = field(default_factory=list)

    def raise_if_invalid(self) -> None:
        """Stop the caller when any check failed."""
        if not self.ok:
            details = "\n".join(f"- {error}" for error in self.errors)
            raise ValueError(f"Generated data failed validation:\n{details}")


def validate_frame(frame: pd.DataFrame, category: Category, n_rows: int) -> ValidationResult:
    """Check shape, unique IDs, the synthetic label, and topic rules."""
    errors: list[str] = []

    missing = [name for name in category.columns if name not in frame.columns]
    if missing:
        errors.append(f"Missing columns: {', '.join(missing)}.")

    extra = [name for name in frame.columns if name not in category.columns]
    if extra:
        errors.append(f"Unexpected columns: {', '.join(extra)}.")

    if len(frame) != n_rows:
        errors.append(f"Expected {n_rows} rows, found {len(frame)}.")

    if frame.isna().any().any():
        empty = frame.columns[frame.isna().any()].tolist()
        errors.append(f"Missing values in: {', '.join(empty)}.")

    if category.id_column in frame.columns:
        ids = frame[category.id_column]
        if ids.duplicated().any():
            errors.append(f"{category.id_column} values are not unique.")

    if SYNTHETIC_COLUMN in frame.columns and not frame.empty:
        labels = set(frame[SYNTHETIC_COLUMN].astype(str).unique())
        if labels != {SYNTHETIC_VALUE}:
            errors.append(
                f"{SYNTHETIC_COLUMN} must be {SYNTHETIC_VALUE!r} on every row."
            )

    if not missing and not extra:
        checkers = {
            "employees": _check_employees,
            "students": _check_students,
            "ecommerce": _check_ecommerce,
            "banking": _check_banking,
            "healthcare": _check_healthcare,
            "real_estate": _check_real_estate,
            "logistics": _check_logistics,
            "insurance": _check_insurance,
        }
        checker = checkers.get(category.key)
        if checker is not None:
            checker(frame, errors)

    return ValidationResult(ok=not errors, errors=errors)


def _check_employees(frame: pd.DataFrame, errors: list[str]) -> None:
    """Title must belong to the department, and pay and joining date must fit experience."""
    titles = frame["job_title"]
    unknown = sorted(set(titles) - set(ROLE_BY_TITLE))
    if unknown:
        errors.append(f"Unknown job titles: {', '.join(unknown)}.")
    else:
        expected = titles.map(lambda title: ROLE_BY_TITLE[title][0]).astype(str)
        mismatched = int((expected != frame["department"].astype(str)).sum())
        if mismatched:
            errors.append(f"{mismatched} job titles do not belong to their department.")

    experience = frame["experience_years"]
    if (~experience.between(0, 40)).any():
        errors.append("experience_years must be between 0 and 40.")

    salary = frame["annual_salary_inr"]
    if (~salary.between(300_000, 7_500_000)).any():
        errors.append("annual_salary_inr is outside 300000 to 7500000.")

    joining = pd.to_datetime(frame["joining_date"], format="%Y-%m-%d", errors="coerce")
    if joining.isna().any():
        errors.append("joining_date must be YYYY-MM-DD.")
        return
    if (joining > pd.Timestamp(AS_OF)).any():
        errors.append(f"joining_date is after {AS_OF.isoformat()}.")
    years = (pd.Timestamp(AS_OF) - joining).dt.days / 365
    drifted = int((years - experience).abs().gt(1.2).sum())
    if drifted:
        errors.append(f"{drifted} joining dates do not match experience_years.")


def _check_students(frame: pd.DataFrame, errors: list[str]) -> None:
    """Grade must be the letter that the marks band requires."""
    unknown_years = sorted(set(frame["school_year"]) - set(SCHOOL_YEARS))
    if unknown_years:
        errors.append(f"Unknown school years: {', '.join(unknown_years)}.")

    marks = frame["marks"]
    if (~marks.between(0, 100)).any():
        errors.append("marks must be between 0 and 100.")

    attendance = frame["attendance_percentage"]
    if (~attendance.between(0, 100)).any():
        errors.append("attendance_percentage must be between 0 and 100.")

    expected = [grade_for_marks(int(mark)) for mark in marks]
    mismatched = sum(grade != letter for grade, letter in zip(frame["grade"], expected))
    if mismatched:
        errors.append(f"{mismatched} grades do not match marks.")


def _check_ecommerce(frame: pd.DataFrame, errors: list[str]) -> None:
    """Price must be the catalog price, and status must be an allowed value."""
    unknown_products = sorted(set(frame["product"]) - set(PRODUCT_PRICES))
    if unknown_products:
        errors.append(f"Unknown products: {', '.join(unknown_products)}.")
    else:
        expected = frame["product"].map(PRODUCT_PRICES).astype(int)
        if (expected != frame["unit_price"].astype(int)).any():
            errors.append("unit_price does not match the product catalog.")

    if (~frame["quantity"].between(1, 10)).any():
        errors.append("quantity must be between 1 and 10.")

    unknown_payments = sorted(set(frame["payment_method"]) - set(PAYMENT_METHODS))
    if unknown_payments:
        errors.append(f"Unknown payment methods: {', '.join(unknown_payments)}.")

    unknown_status = sorted(set(frame["order_status"]) - set(ORDER_STATUSES))
    if unknown_status:
        errors.append(f"Unknown order statuses: {', '.join(unknown_status)}.")


def _check_allowed(
    frame: pd.DataFrame,
    column: str,
    allowed: set[str] | tuple[str, ...],
    errors: list[str],
) -> bool:
    """Report values outside ``allowed``. Returns True when every value is known."""
    unknown = sorted(set(frame[column].astype(str)) - set(allowed))
    if unknown:
        errors.append(f"Unknown {column} values: {', '.join(unknown)}.")
        return False
    return True


def _check_dates(
    frame: pd.DataFrame,
    column: str,
    max_age_days: int,
    errors: list[str],
) -> None:
    """Dates must be YYYY-MM-DD, not after AS_OF, and not older than the window."""
    dates = pd.to_datetime(frame[column], format="%Y-%m-%d", errors="coerce")
    if dates.isna().any():
        errors.append(f"{column} must be YYYY-MM-DD.")
        return
    as_of = pd.Timestamp(AS_OF)
    if (dates > as_of).any():
        errors.append(f"{column} is after {AS_OF.isoformat()}.")
    age = (as_of - dates).dt.days
    if (age > max_age_days).any():
        errors.append(f"{column} is older than {max_age_days} days.")


def _check_banking(frame: pd.DataFrame, errors: list[str]) -> None:
    """Account, channel, type, and status must be known; amounts and dates must fit."""
    _check_allowed(frame, "account_type", ACCOUNT_TYPES, errors)
    _check_allowed(frame, "channel", BANK_CHANNELS, errors)
    _check_allowed(frame, "transaction_type", TRANSACTION_TYPES, errors)
    _check_allowed(frame, "transaction_status", TRANSACTION_STATUSES, errors)

    if (~frame["amount_inr"].between(100, 2_000_000)).any():
        errors.append("amount_inr must be between 100 and 2000000.")

    _check_dates(frame, "transaction_date", 730, errors)


def _check_healthcare(frame: pd.DataFrame, errors: list[str]) -> None:
    """Specialty fee, visit wait range, status, and appointment date must agree."""
    known_specialty = _check_allowed(
        frame, "specialty", tuple(SPECIALTY_FEES), errors
    )
    known_visit = _check_allowed(frame, "visit_type", VISIT_TYPES, errors)
    _check_allowed(frame, "appointment_status", APPOINTMENT_STATUSES, errors)

    if known_specialty:
        expected = frame["specialty"].map(
            lambda name: SPECIALTY_FEES[name][0]
        ).astype(int)
        if known_visit:
            expected = expected + (
                frame["visit_type"] == "Emergency"
            ) * EMERGENCY_SURCHARGE_INR
            mismatched = int((expected != frame["consultation_fee_inr"]).sum())
            if mismatched:
                errors.append(
                    f"{mismatched} consultation fees do not match specialty and visit type."
                )

    if known_visit:
        for kind, (low, high) in WAIT_RANGES.items():
            wait = frame.loc[frame["visit_type"] == kind, "wait_minutes"]
            if (~wait.between(low, high)).any():
                errors.append(
                    f"{kind} wait_minutes must be between {low} and {high}."
                )

    _check_dates(frame, "appointment_date", 180, errors)


def _check_real_estate(frame: pd.DataFrame, errors: list[str]) -> None:
    """Type must bound area and bedrooms; price must follow city and size."""
    known_city = _check_allowed(
        frame, "city", tuple(CITY_PRICE_PER_SQFT), errors
    )
    known_property = _check_allowed(
        frame, "property_type", tuple(PROPERTY_AREAS), errors
    )
    _check_allowed(frame, "furnishing", FURNISHING_LEVELS, errors)
    _check_allowed(frame, "listing_status", LISTING_STATUSES, errors)

    if known_property:
        for kind, (low, high, _) in PROPERTY_AREAS.items():
            rows = frame[frame["property_type"] == kind]
            if rows.empty:
                continue
            if (~rows["area_sqft"].between(low, high)).any():
                errors.append(f"{kind} area_sqft must be between {low} and {high}.")
            bed_low, bed_high = PROPERTY_BEDROOMS[kind]
            if (~rows["bedrooms"].between(bed_low, bed_high)).any():
                errors.append(
                    f"{kind} bedrooms must be between {bed_low} and {bed_high}."
                )

        if known_city:
            rate = frame["city"].map(
                lambda name: CITY_PRICE_PER_SQFT[name][0]
            ).astype(int)
            factor = 1 + 0.02 * (frame["bedrooms"] - 1)
            area_value = frame["area_sqft"] * rate * factor
            # The generator adds at most a 10% spread, then rounds to 10000.
            too_low = frame["price_inr"] < area_value * 0.90 - 10_000
            too_high = frame["price_inr"] > area_value * 1.10 + 10_000
            if (too_low | too_high).any():
                errors.append("price_inr does not match city, area, and bedrooms.")

    _check_dates(frame, "listing_date", 365, errors)


def _check_logistics(frame: pd.DataFrame, errors: list[str]) -> None:
    """Cities, distance, weight, service, and cost must agree with the shipment."""
    known_carrier = _check_allowed(frame, "carrier", tuple(CARRIERS), errors)
    known_city = _check_allowed(
        frame, "origin_city", tuple(CITY_COORDINATES), errors
    )
    known_city = (
        _check_allowed(
            frame, "destination_city", tuple(CITY_COORDINATES), errors
        )
        and known_city
    )
    known_service = _check_allowed(
        frame, "service_level", tuple(SERVICE_LEVELS), errors
    )
    _check_allowed(frame, "delivery_status", DELIVERY_STATUSES, errors)

    routes = int(
        (
            frame["origin_city"].astype(str)
            == frame["destination_city"].astype(str)
        ).sum()
    )
    if routes:
        errors.append(f"{routes} shipments have the same origin and destination.")

    if (~frame["weight_kg"].between(0.1, 50.0)).any():
        errors.append("weight_kg must be between 0.1 and 50.0.")

    if (~frame["distance_km"].gt(0)).any():
        errors.append("distance_km must be greater than 0.")
    elif known_city:
        expected = pd.Series(
            [
                round(distance_km(start, end), 1)
                for start, end in zip(frame["origin_city"], frame["destination_city"])
            ],
            index=frame.index,
        )
        if (expected - frame["distance_km"]).abs().gt(0.15).any():
            errors.append("distance_km does not match the city pair.")

    if known_carrier and known_service:
        expected = pd.Series(
            [
                shipping_cost_inr(carrier, level, weight, distance)
                for carrier, level, weight, distance in zip(
                    frame["carrier"],
                    frame["service_level"],
                    frame["weight_kg"],
                    frame["distance_km"],
                )
            ],
            index=frame.index,
        )
        if (expected != frame["shipping_cost_inr"]).any():
            errors.append(
                "shipping_cost_inr does not match carrier, service, weight, and distance."
            )

    _check_dates(frame, "shipment_date", 60, errors)


def _check_insurance(frame: pd.DataFrame, errors: list[str]) -> None:
    """Cover, risk, premium, status, and start date must agree with the policy."""
    known_policy = _check_allowed(
        frame, "policy_type", tuple(POLICY_TYPES), errors
    )
    _check_allowed(frame, "policy_status", POLICY_STATUSES, errors)

    if (~frame["risk_score"].between(1, 100)).any():
        errors.append("risk_score must be between 1 and 100.")

    if known_policy:
        for kind, (_, low, high, _) in POLICY_TYPES.items():
            cover = frame.loc[frame["policy_type"] == kind, "coverage_inr"]
            if (~cover.between(low, high)).any():
                errors.append(
                    f"{kind} coverage_inr must be between {low} and {high}."
                )

        expected = pd.Series(
            [
                annual_premium_inr(kind, cover, risk)
                for kind, cover, risk in zip(
                    frame["policy_type"],
                    frame["coverage_inr"],
                    frame["risk_score"],
                )
            ],
            index=frame.index,
        )
        if (expected != frame["annual_premium_inr"]).any():
            errors.append(
                "annual_premium_inr does not match policy type, cover, and risk score."
            )

    _check_dates(frame, "start_date", 3650, errors)
