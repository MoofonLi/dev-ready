# Requirements — kettle

## Problem Statement

A website for the coffee shop Morning Kettle, where guests book a table and staff see the bookings. (Owner, 2026-12-20)

## Project goals

- G1. Guests book a table on a phone without an account. (Owner, 2026-12-20; setup)

## Never acceptable

- N1. Two guests get the same last table. (Owner, 2026-12-20; setup)

## Design principles

- P1. {principle} (Owner, 2026-12-22; all booking screens)

## Functional Requirements

### Booking

- FR-1. Twenty guests try for the last table at once: one gets it, the others see that it is full. check: backend/tests/api/routes/test_bookings.py
- FR-2. A signed-in member of staff cancels a booking, and its table is free again. check: backend/tests/api/routes/test_bookings.py

## Out of Scope

- Payments and deposits. (Owner, 2026-12-20)
