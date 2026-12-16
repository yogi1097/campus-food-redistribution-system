# CMU After Hours Food Service

**Central Michigan University · BIS 698 · Group 2**

![Python 3.11 or newer](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-9A0000?logo=streamlit&logoColor=white)
![MySQL 8](https://img.shields.io/badge/MySQL-8-00758F?logo=mysql&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Altair](https://img.shields.io/badge/Altair-315B7D)

Dining staff can offer surplus meals for same-night pickup. Students can check allergens, see how many servings remain and reserve food before the pickup window closes. Administrators can compare how much food each dining hall offered, how much students reserved and how much they collected.

[Application walkthrough](#application-walkthrough) · [System design](#system-design) · [Local setup](#local-setup) · [Demo accounts](#demo-accounts)

![Administrator dashboard comparing food posted, claimed and collected across dining halls](docs/screenshots/admin-dashboard.png)

## Reading the dashboard

Use the date and dining hall filters to compare **Dine & Connect** with **The Eatery**. Download the filtered report as a CSV for further analysis.

| Metric | How the app calculates it |
| --- | --- |
| Food posted | Total servings that staff made available |
| Food claimed | Servings in all orders except cancellations, including expired orders |
| Completed pickups | Servings that staff marked as picked up |
| No-show rate | Expired servings divided by the sum of expired and collected servings |
| Estimated food waste reduction | Collected servings multiplied by 0.75 pounds, rounded to the nearest pound |

For example, if students collect 18 servings and 2 expire, the no-show rate is **10%**. The calculation excludes orders still awaiting pickup. The app generates up to 60 days of sample history, so the dashboard illustrates how the service could be evaluated. Actual campus waste reduction has yet to be measured.

## Application walkthrough

### Student reservations

Students can browse the evening menu, compare prices and pickup windows, and reserve one or two servings of an item. **My Orders** separates active reservations from order history.

![Student menu with available meals and pickup times](docs/screenshots/student-dashboard.png)

<details>
<summary>View sign-in, checkout, the pickup ticket and order history</summary>

#### Sign in

![Sign-in form](docs/screenshots/login.png)

#### Review and reserve

![Checkout with serving quantity, pickup details and simulated payment](docs/screenshots/checkout.png)

#### Collect an order

The confirmation screen provides an order code and QR ticket. Dining staff enter the order code to verify pickup.

![Order confirmation and pickup ticket](docs/screenshots/order-confirmation.png)

#### Track orders

![Active reservations and past orders](docs/screenshots/my-orders.png)

</details>

### Dining hall operations

Staff set the price, serving count and pickup window for each posting. They can then mark orders ready, verify pickups and resolve unavailable items.

![Staff dashboard for managing reservations and pickups](docs/screenshots/staff-dashboard.png)

<details>
<summary>View the menu management screen</summary>

![Menu management screen for editing surplus food postings](docs/screenshots/manage-menu.png)

</details>

### What happens when two students reserve the last slice?

Suppose one slice of cheese pizza remains. The first reservation locks the posting in MySQL while the app checks availability, reduces the serving count and saves the order. The second reservation waits for that transaction to finish. If the first succeeds, the second student sees a sold-out message. The app also checks for an existing active reservation by the same student for that posting.

On each full app run, the app checks for missed pickup windows. It marks overdue orders in **Preparing** or **Ready** status as **Expired** and keeps them in order history. Expired servings stay off the menu. See the [reservation and expiration logic](db/repo.py).

## System design

The diagrams document the team's original design. The working prototype supports one food posting per order, simulated checkout and in-app status tracking. The broader design also shows a cart and notification flows. The prototype does not send email, SMS or push alerts.

<details>
<summary>Context diagram · Students, dining staff and administrators</summary>

![Context diagram showing menu requests, availability updates and reports](docs/diagrams/context-diagram.webp)

</details>

<details>
<summary>Level 0 data flow diagram · From sign-in to reporting</summary>

![Level 0 diagram of seven processes and the data stores they use](docs/diagrams/level-0-dfd.webp)

</details>

<details>
<summary>Entity relationship diagram · Original database design</summary>

![Conceptual relationships among food items, dining halls, postings, users and orders](docs/diagrams/erd.webp)

</details>

### Implemented MySQL schema

The [SQL schema](db/schema.sql) uses six tables. For example, a pizza posting stores the dining hall and allergens directly, and an order references that posting through `posting_id`. The order also keeps the item name and price at the time of reservation so later menu edits preserve the order history.

| Table | Purpose |
| --- | --- |
| `users` | Account details, roles, password hashes and notification preferences |
| `postings` | Food listings, quantities, prices, allergens and pickup windows |
| `orders` | Reservations, payment references, order status and pickup times |
| `activity` | Events such as order placement, pickup and cancellation |
| `sessions` | Hashed sign-in tokens and expiration times |
| `app_meta` | Bookkeeping for daily demo data generation |

## Local setup

Use Python 3.11 or newer, MySQL Server 8 and a fresh local database. These commands use Windows PowerShell. You can run the project without access to a university database.

### 1. Install the Python dependencies

Open a terminal in the project folder that contains `app.py` and `requirements.txt`.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Create local configuration files

Run these commands once. Keep the original templates unchanged.

```powershell
Copy-Item .\db\mysql_setup.sql .\db\mysql_setup.local.sql
Copy-Item .\.streamlit\secrets.example.toml .\.streamlit\secrets.toml
```

1. Choose a password for the local MySQL application account. Replace both password placeholders in `db/mysql_setup.local.sql` and the matching placeholder in `.streamlit/secrets.toml`.
2. In MySQL Workbench, connect to your local server as a database administrator. Open and run `db/mysql_setup.local.sql` to create the `after_hours` database and the `after_hours_app` account.
3. Keep both local files private. The project's `.gitignore` excludes them.

### 3. Start the app

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open [the local app](http://127.0.0.1:8501). On first launch, the app creates the tables and loads [sample accounts, menus and orders](db/seed.py).

## Demo accounts

The following fictional accounts belong to the local prototype. Use them only with sample data, and keep the demo server private.

| Role | Email | Demo password |
| --- | --- | --- |
| Student | `alex@cmich.edu` | `student123` |
| Dining staff | `jordan@cmich.edu` | `staff123` |
| Administrator | `nia@cmich.edu` | `admin123` |

### Try a reservation from start to finish

1. Sign in as the student and choose an available item before its pickup window ends. If the student already has an active order for that item, choose another.
2. Use test card `4242-4242-4242-4242`, a future expiry date and any three-digit CVC. The checkout simulates payment and makes no charge. Use test details only.
3. Copy the order code, sign out and sign in as dining staff. Mark the order ready and verify the code to complete pickup.
4. Sign in as the administrator, select the relevant dining hall and review the completed pickup in the dashboard.

## Group 2

Yogesh Kumar, Vishesh Kumar Malathkar, Fahim Mahtab, Hari Shekar Kavitapu, and Manakdeep Kaur
