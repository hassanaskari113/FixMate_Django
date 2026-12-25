# FixMate

A web-based service marketplace that connects **customers** who need a job done (plumbing, electrical, cleaning...) with **providers** who offer those services.

**Course:** Web Technologies  
**Student:** Rabia Mubeen (BCSF24M024)
**Group member:**  Syed Hassan Askari (BCSF24M029)    
**Submitted to:** Sir Numan Shafi

---

## 1. What FixMate does

1. A **customer** registers and posts a request: category, description, budget range, the date and time they need it done by, a location, and optional photos.
2. A **provider** registers, builds a profile (bio, experience, services, service areas) and waits for **admin verification**.
3. Once approved, the provider sees only the requests that **match** their services and areas, and submits an **offer** (price and arrival time).
4. The customer compares offers and **accepts one**. This creates a **booking**, rejects the other offers and closes the request, all in one database transaction.
5. The customer marks the booking **completed** and leaves a **review** (rating 1 to 5, text, images). Reviews appear on the provider's public page.
6. **Staff** manage everything from Django admin and see platform numbers on a statistics dashboard.

---

## 2. Technology stack

| Layer | Choice |
|---|---|
| Backend | Django 5.2 LTS (MVT), Python 3.10+ |
| Views | **Class-based views only**; role guards are mixins |
| Templates | Django Template Language, HTML5 |
| Styling | Two plain CSS files using CSS variables: `main.css` (base) and `theme.css` (visual theme and responsive rules). No Bootstrap or Tailwind |
| Client side | Vanilla JavaScript (4 small files) |
| Database | SQLite (development) |
| Authentication | Django sessions (`authenticate`, `login`, `logout`) |
| Images | Pillow |
| Secrets | `python-dotenv` and a `.env` file |

`requirements.txt` contains exactly: `Django>=5.2,<5.3`, `Pillow`, `python-dotenv`.  
Not used: Django REST Framework, JWT, Firebase, React/Angular/Vue, Bootstrap, Tailwind.

Fonts (Geist, Playfair Display) load from Google Fonts and page photos load from Pexels, so both need an internet connection.

---

## 3. Getting started (Linux)

### Requirements
Python 3.10 or newer, pip, `venv`, and Git.

### Setup

```bash
# 1. get the code
git clone https://github.com/rabiamubeen06/FIXMATE_DJANGO.git fixmate
cd fixmate

# 2. virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. dependencies
pip install -r requirements.txt

# 4. environment variables
cp .env.example .env        # then edit SECRET_KEY

# 5. database
python manage.py migrate

# 6. starter categories, services and areas
python manage.py seed_data

# 7. an admin account
python manage.py createsuperuser

# 8. run
python manage.py runserver
```

Open <http://127.0.0.1:8000/> for the site and <http://127.0.0.1:8000/admin/> for Django admin.

### Environment variables (`.env`)

| Variable | Meaning | Example |
|---|---|---|
| `SECRET_KEY` | Django secret key. Use a long random value. | `change-me` |
| `DEBUG` | `True` in development, `False` in production | `True` |
| `ALLOWED_HOSTS` | Comma-separated hostnames | `127.0.0.1,localhost` |

`.env`, `db.sqlite3`, `media/` and `venv/` are in `.gitignore` and must never be committed.

### Media files
Uploaded images are stored under `media/` (`users/`, `request_images/`, `review_images/`) and served by Django only when `DEBUG=True`. In production the web server must serve `/media/` and must not execute scripts there.

### Trying the full flow in the browser

1. Run `seed_data` and log in to `/admin/` as the superuser.
2. Register a **customer** and a **provider** (use two browsers or a private window).
3. As the provider, fill in the provider profile. Choose a service and an area (e.g. Gulberg).
4. In admin, open **Provider profiles**, tick the provider and run **Approve selected providers**.
5. As the customer, create a request in the matching category with a location such as "House 5, Gulberg, Lahore".
6. As the provider, open **Matching requests** and submit an offer.
7. As the customer, open the request and accept the offer.
8. Mark the booking completed, then write a review.
9. Log in as staff to see the statistics dashboard.

---

## 4. The three apps

Each app has one job. The dependency runs one way only:

```
catalog  ->  accounts  ->  marketplace
```

An app may import from the apps before it, never after. `catalog` imports nothing from our apps; `accounts` may use `catalog`; `marketplace` may use both. Where `accounts` needs a marketplace page (for example the post-login redirect), it uses URL **names** only, so there is no circular import.

| App | Owns | In one phrase |
|---|---|---|
| `catalog` | `ServiceCategory`, `Service`, `ServiceArea` | What can be booked |
| `accounts` | `User`, `ProviderProfile` | Who the people are |
| `marketplace` | `ServiceRequest`, `RequestImage`, `Offer`, `Booking`, `Review`, `ReviewImage` | The deal cycle |

---

## 5. Data model

### The 11 models

| # | Model | App | Purpose |
|---|---|---|---|
| 1 | `User` (extends `AbstractUser`) | accounts | Login account. Role `C` (Customer) or `P` (Provider). Admins are identified by `is_staff`, never by role. |
| 2 | `ServiceCategory` | catalog | Top-level group, e.g. Plumbing |
| 3 | `Service` | catalog | A service in a category |
| 4 | `ServiceArea` | catalog | A named area a provider serves |
| 5 | `ProviderProfile` | accounts | One per provider: bio, experience, verification status, services, areas |
| 6 | `ServiceRequest` | marketplace | A customer's job request |
| 7 | `RequestImage` | marketplace | Photos on a request |
| 8 | `Offer` | marketplace | A provider's bid on a request |
| 9 | `Booking` | marketplace | Created when an offer is accepted |
| 10 | `Review` | marketplace | One review per completed booking |
| 11 | `ReviewImage` | marketplace | Photos on a review |

### Relationships (ERD in text form)

```
ServiceCategory 1 --< Service
ServiceCategory 1 --< ServiceRequest
User (customer) 1 --< ServiceRequest
User            1 -- 1 ProviderProfile
ProviderProfile >--< Service         (junction table)
ProviderProfile >--< ServiceArea     (junction table)
ServiceRequest  1 --< RequestImage
ServiceRequest  1 --< Offer
ProviderProfile 1 --< Offer
Offer           1 -- 1 Booking
Booking         1 -- 1 Review
Review          1 --< ReviewImage
```

### Status codes

| Model | Codes |
|---|---|
| `User.role` | `C` Customer, `P` Provider |
| `ProviderProfile.verification_status` | `P` Pending, `A` Approved, `R` Rejected |
| `ServiceRequest.status` | `O` Open, `C` Closed, `E` Expired |
| `Offer.status` | `P` Pending, `A` Accepted, `R` Rejected, `E` Expired |
| `Booking.status` | `CONF` Confirmed, `COMP` Completed, `CANC` Cancelled |

### Database constraints

| Constraint | Effect |
|---|---|
| `positive_price` (Offer) | price must be greater than 0 |
| `one_offer_per_request` (Offer) | unique on (request, provider): one offer per provider per request |
| `positive_final_price` (Booking) | final price must be greater than 0 |
| `rating_between_1_and_5` (Review) | rating must be 1 to 5 |
| `phone_number` unique and nullable | many users may have no phone (stored as NULL); forms never save `""` |
| `Offer` -> `Booking` -> `Review` are OneToOne | at most one booking per offer and one review per booking |

### Database tables
13 domain tables: the 11 models plus the 2 automatic many-to-many junction tables (`accounts_providerprofile_services` and `accounts_providerprofile_service_areas`). Table names follow `<app>_<model>`.

---

## 6. Business rules (our design decisions)

Where the project brief left behaviour open, these are the choices we made and stay consistent with.

| Topic | Rule |
|---|---|
| Authentication | Django session authentication only. |
| Admins | Identified by `is_staff`, not by role. Staff are neither customers nor providers. |
| Urgency | The date and time by which the customer wants the job done. Must be in the future when the request is created. |
| Budget | `min_budget` must not exceed `max_budget` (checked in the form). |
| Matching | A provider sees a request only if the provider is **Approved**, the request is **Open**, the request's category equals the category of one of the provider's services, **and** a provider service-area name appears (case-insensitive) in the request's location text. No geolocation is claimed. Requests the provider already bid on show an "Offer submitted" badge. |
| Who can offer | Approved providers only, on Open requests, price > 0, future arrival time, one offer per request. |
| Accept offer | One atomic transaction: lock request and offers, check owner and Open, set the chosen offer Accepted, reject the other Pending offers, create the Booking (`scheduled_time` = arrival time, `final_price` = price), close the request. Any failure rolls everything back. |
| Reject offer | The customer may reject a Pending offer on their own Open request. |
| Cancel booking | Only Confirmed bookings. A reason is required. The customer or the booking's provider may cancel. |
| Complete booking | Only Confirmed bookings, and **only the customer** (the provider cannot). |
| Reopen after cancel | The request returns to Open only if the scheduled time is still in the future and no other active booking exists. The cancelled offer stays Accepted as history, other offers stay Rejected, and the cancelled provider cannot re-bid (unique constraint). |
| Expiry | Admin action "Expire selected requests" turns Open requests into Expired and their Pending offers into Expired. |
| Reviews | Only for Completed bookings, only by that booking's customer, once per booking, rating 1 to 5, multiple images allowed. |
| Rejected provider edits | A rejected provider who edits the profile goes back to Pending for a new review. |
| Uploads | Images only (JPG, PNG, WEBP), 2 MB for profile pictures and 5 MB for request and review images, random UUID filenames. |

---

## 7. Project structure

```
fixmate/                          project root
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── fixmate/                      PROJECT CONFIG
│   ├── settings.py               apps, AUTH_USER_MODEL, media, static, messages, .env
│   └── urls.py                   admin/ + each app's urls.py + media (DEBUG only)
│
├── catalog/                      WHAT CAN BE BOOKED
│   ├── models.py                 ServiceCategory, Service, ServiceArea
│   ├── admin.py
│   ├── views.py                  HomeView, AboutView, CategoryListView
│   ├── urls.py
│   ├── management/commands/seed_data.py
│   └── templates/catalog/        home, about, categories
│
├── accounts/                     WHO THE PEOPLE ARE
│   ├── models.py                 User, ProviderProfile
│   ├── forms.py                  RegisterForm, LoginForm, ProfileForm, ProviderProfileForm
│   ├── views.py                  register, login, profile, provider profile, verification
│   ├── mixins.py                 role guards
│   ├── validators.py             check_image(): type, size, UUID rename
│   ├── signals.py                delete profile picture file on post_delete
│   ├── admin.py                  approve / reject provider actions
│   ├── tests.py
│   └── templates/accounts/       register, login, profile, provider form, verification status
│
├── marketplace/                  THE DEAL CYCLE
│   ├── models.py                 request, image, offer, booking, review, review image
│   ├── admin.py                  inlines, expire action, read-only offers/bookings
│   ├── signals.py                delete request/review image files on post_delete
│   ├── urls.py                   all marketplace routes
│   ├── forms/                    fields, request, offer, booking, review forms
│   ├── services/                 matching, offers, bookings, reviews, stats
│   ├── views/                    dashboard, request, offer, booking, review views
│   ├── templatetags/rating_tags.py   star rating display
│   ├── tests/                    helpers + test files
│   └── templates/marketplace/    dashboards, requests, offers, bookings, reviews, stats
│
├── templates/                    SHARED
│   ├── base.html                 main layout with {% block content %}
│   ├── auth_base.html            photo and form layout for login and register
│   ├── dashboard_base.html       sidebar layout for the three dashboards
│   ├── admin/base_site.html      FixMate colours for Django admin
│   └── partials/                 navbar, footer, messages, pagination, status badges, post-request button
│
├── static/
│   ├── css/                      main.css, theme.css
│   ├── img/                      logo.svg, logo-mark.svg
│   └── js/                       ui.js, image_preview.js, confirm.js, form_helpers.js
└── media/                        uploads (not committed)
```

`catalog` and `accounts` are small, so they use single files. `marketplace` is large, so it is split by feature inside `forms/`, `services/`, `views/` and `tests/`.

### Where the logic lives

| Layer | Job | Must not |
|---|---|---|
| **View** | Receives the request, runs the guard, calls the form and service, picks the template | contain business rules |
| **Form** | Validates input | change the database beyond saving its own object |
| **Service** | Business rules, `transaction.atomic()` for multi-step work | touch the request or HTML |
| **Model** | Stores data, enforces DB constraints | |
| **Template** | Displays data | contain logic beyond display |

### Request flow

```
Browser -> fixmate/urls.py      (picks the app's urls.py)
        -> app urls.py          (finds the route by name)
        -> class-based view     (mixin checks login and role first)
        -> form                 (validates input)
        -> service              (business work, atomic if multi-step)
        -> model / ORM          (reads or writes the database)
        -> view picks template and passes context
        -> template renders HTML
```

---

## 8. Roles and permissions

| Guard (mixin) | Allows | Others get |
|---|---|---|
| `CustomerRequiredMixin` | Customers | 403 (anonymous: redirect to login) |
| `ProviderRequiredMixin` | Providers | 403 |
| `ApprovedProviderRequiredMixin` | Providers whose status is Approved | 403 |
| `CustomerOrProviderRequiredMixin` | Either role (booking pages, provider pages) | 403 |
| `StaffRequiredMixin` | `is_staff` users | 403 |

Mixins are placed first in each view's base class list. Staff never pass the customer or provider checks. Beyond role checks, every private object is fetched through an **owner check** (for example `get_object_or_404(ServiceRequest, pk=pk, customer=request.user)`), so another user's request, offer or booking returns 404 rather than leaking its existence.

### After login

| User | Lands on |
|---|---|
| Customer | `customer_dashboard` |
| Provider | `provider_dashboard` |
| Staff | `staff_stats` |

---

## 9. Pages and URL names

URL names are flat (no namespaces). Templates always use `{% url 'name' %}`.

| Area | Page | URL name | Path |
|---|---|---|---|
| Public | Landing | `home` | `/` |
| Public | About | `about` | `/about/` |
| Public | Categories and services | `categories` | `/categories/` |
| Public | Register | `register` | `/register/` |
| Public | Login / Logout | `login` / `logout` | `/login/` `/logout/` |
| Both roles | Profile settings | `profile` | `/profile/` |
| Provider | Profile setup / edit | `provider_profile_edit` | `/provider/profile/` |
| Provider | Verification status | `verification_status` | `/provider/verification/` |
| Customer | Dashboard | `customer_dashboard` | `/customer/dashboard/` |
| Customer | Create request | `request_create` | `/customer/requests/new/` |
| Customer | My requests | `my_requests` | `/customer/requests/` |
| Customer | Request detail with offers | `request_detail` | `/customer/requests/<id>/` |
| Customer | Accept / reject offer | `offer_accept` / `offer_reject` | `/customer/offers/<id>/accept/` `.../reject/` |
| Customer | My bookings | `customer_bookings` | `/customer/bookings/` |
| Customer | Submit review | `review_create` | `/bookings/<id>/review/` |
| Customer | Complete booking | `booking_complete` | `/bookings/<id>/complete/` |
| Provider | Dashboard | `provider_dashboard` | `/provider/dashboard/` |
| Provider | Matching requests | `matching_requests` | `/provider/requests/` |
| Provider | Matching request detail | `matching_request_detail` | `/provider/requests/<id>/` |
| Provider | Submit offer | `offer_create` | `/provider/requests/<id>/offer/` |
| Provider | My offers | `my_offers` | `/provider/offers/` |
| Provider | My bookings | `provider_bookings` | `/provider/bookings/` |
| Both | Booking detail | `booking_detail` | `/bookings/<id>/` |
| Both | Cancel booking | `booking_cancel` | `/bookings/<id>/cancel/` |
| Both | Provider public page and reviews | `provider_detail` | `/providers/<id>/` |
| Staff | Statistics dashboard | `staff_stats` | `/dashboard/stats/` |
| Staff | Django admin | | `/admin/` |

---

## 10. The deal cycle in detail

### Matching (`marketplace/services/matching.py`)
`matching_requests_for(provider)` returns an empty result unless the provider is Approved and has at least one service area. Otherwise it filters Open requests by the provider's service categories, then keeps those whose location text contains any of the provider's area names (`icontains`). An `Exists` subquery marks requests the provider has already bid on.

### Submitting an offer (`marketplace/services/offers.py`)
`submit_offer()` checks price and arrival time, then re-reads the request under `select_for_update()` and runs `check_can_offer()` (approved, Open, no active booking, no earlier offer). The database unique constraint is the last line of defence against double clicks.

### Accepting an offer (`accept_offer()`)
Six steps in one `transaction.atomic()` block:

1. Lock the request and all its offers.
2. Verify the owner, that the request is Open, that it has no active booking, and that the offer is Pending.
3. Mark the chosen offer Accepted.
4. Mark every other Pending offer Rejected.
5. Create the Booking (time and price copied from the offer).
6. Close the request.

If any step raises, nothing is saved.

### Bookings (`marketplace/services/bookings.py`)
`cancel_booking()` requires a reason and a Confirmed booking, then calls `try_reopen()`. `complete_booking()` is customer-only. `bookings_for_user()` limits every fetch to bookings the person actually takes part in.

### Reviews (`marketplace/services/reviews.py`)
`create_review()` saves the review and its images together or not at all. `rating_summary()` and `reviews_for_provider()` feed the provider page and the offer list (average rating shown next to each offer).

### Statistics (`marketplace/services/stats.py`)
`platform_stats()` returns user counts, pending and approved providers, request counts, booking counts by status, review count and average rating for the staff dashboard.

---

## 11. Admin panel

Every model is registered with `list_display`, `list_filter` and `search_fields`. Categories, services and areas are managed here and never hardcoded.

| Where | Feature |
|---|---|
| Provider profiles | Actions: **Approve selected providers**, **Reject selected providers** |
| Service requests | `RequestImage` inline; action **Expire selected requests** (also expires Pending offers) |
| Reviews | `ReviewImage` inline |
| Offers and bookings | Viewable in admin (read-only: no manual add or change) |
| `/dashboard/stats/` | Staff-only statistics page |

---

## 12. Security

- Django password hashers; session login with automatic session key rotation.
- Secure session and CSRF cookie flags when `DEBUG=False`.
- Role mixins on every private view plus object-level owner checks.
- ORM only (parameterised queries); templates auto-escape and never use `|safe` on user content.
- `CsrfViewMiddleware` on and `{% csrf_token %}` in every POST form; logout is a POST form.
- All validation is server side (forms and DB constraints); JavaScript is only a convenience.
- Uploads: image types only (checked with Pillow), size limits, extension check, UUID filenames.
- `transaction.atomic()` plus `select_for_update()` for multi-step actions.
- Image files are deleted from disk when their records are deleted (`post_delete` signals).
- Secrets live in `.env`, which is git-ignored. Use `DEBUG=False` and a proper `ALLOWED_HOSTS` in production.

---

## 13. User interface

### Layouts
- `base.html` is the main layout, with the `_navbar`, `_footer` and `_messages` partials.
- `auth_base.html` (login, register) places a photo beside the form.
- `dashboard_base.html` (customer, provider and staff dashboards) adds a sidebar.
- `theme.css` loads after `main.css` and overrides it.

### Navigation
- Links change by role. Profile and Logout sit in the **Account** dropdown, with Verification added for providers.
- At 1100px and below, the navbar becomes a menu button. The menu closes on a link tap, an outside tap or the Escape key.

### Responsive design
- Built with CSS Grid, Flexbox and media queries.
- At 900px and below, columns stack and the dashboard sidebar is hidden, since the menu covers navigation.
- At 640px and below, tables are shown as stacked cards with a label on each value.

### Feedback and motion
- Lists show empty states, field errors appear beside fields, and success and error banners use Django messages.
- Sections fade in on scroll. This is turned off when the device asks for reduced motion.

### JavaScript (vanilla)
- `ui.js` runs the navbar, mobile menu, table labels and scroll effects.
- `image_preview.js` shows thumbnails for file inputs marked `data-preview`.
- `confirm.js` asks "are you sure?" on forms marked `data-confirm`.
- `form_helpers.js` disables the submit button after a click (`data-loading`) and warns when min budget exceeds max.

---

## 14. Testing

```bash
python manage.py test
```

Tests use `django.test.TestCase` and the test `Client`.

| File | What it covers |
|---|---|
| `accounts/tests.py` | Public pages; registration and redirect; empty phone saved as NULL; role guards; login and invalid login; provider profile with services and areas; editing does not create a second profile; rejected provider returns to Pending on edit; customer blocked from provider pages; unapproved provider blocked from matching; admin approve and reject actions |
| `marketplace/tests/test_requests.py` | Create with multiple images; min greater than max rejected; past urgency rejected; non-image rejected; another customer's request is 404; provider cannot create a request; expire action |
| `marketplace/tests/test_matching.py` | Case-insensitive matching; hidden cases (wrong category, wrong area, non-Open); pending provider sees nothing; matching views |
| `marketplace/tests/test_pages_render.py` | Dashboards show real counts; pending provider's dashboard hides matching requests |
| `marketplace/tests/test_workflow.py` | The deal cycle: offer rules, accept and reject, cancel and complete, expiry, reviews, access by other users |

---

## 15. Seed data

`python manage.py seed_data` (safe to run twice) creates:

- **6 categories** with services: Plumbing, Electrical, Cleaning, Carpentry, Appliance Repair, Painting.
- **8 service areas** (Lahore): Gulberg, DHA, Johar Town, Model Town, Bahria Town, Iqbal Town, Faisal Town, Cantt.

Because matching compares area names with the request's location text, customers should write the area name in their location (for example "Street 4, DHA Phase 5, Lahore").

---

## 16. Constraints followed

- Django MVT only, **class-based views only**.
- Plain custom CSS and vanilla JavaScript.
- No packages beyond Django, Pillow and python-dotenv.
- Session authentication, ORM only, CSRF on every POST form, object-level owner checks everywhere.

---
