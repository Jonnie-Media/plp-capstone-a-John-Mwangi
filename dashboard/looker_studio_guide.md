# Build the Looker Studio dashboard (Lab 4.7)

Your submission needs a **live** dashboard link in the README. Allow about 45 minutes. The file `reports/dashboard.png` is only a layout preview made with Matplotlib; replace it with a screenshot of your real dashboard.

## 1. Connect the data
1. Go to <https://lookerstudio.google.com> > **Create > Report > File Upload** and upload `dashboard/dashboard_data.csv` (about 64,600 rows, no personal data).
2. Check the field types: `order_date` = Date; money columns = Number (currency KES); the rest = Text.

## 2. Add calculated fields (Resource > Manage added data sources > Edit > Add a field)
| Field | Formula |
|---|---|
| Discount rate | `SUM(discount_amount) / SUM(gross_revenue)` |
| Gross margin | `SUM(gross_profit) / SUM(net_revenue)` |
| Orders | `COUNT_DISTINCT(order_id)` |
| Avg order value | `SUM(net_revenue) / COUNT_DISTINCT(order_id)` |
| Loss-making lines % | `SUM(CASE WHEN gross_profit < 0 THEN 1 ELSE 0 END) / COUNT(line_id)` |

Set Discount rate, Gross margin and Loss-making lines % to **Percent**.

## 3. Layout (one page, 16:9; follow the preview image)
| Zone | Content |
|---|---|
| Top-left | Title: "Savannah Mart - Margin Dashboard FY2025" and a one-line subtitle |
| Top-right | **Filter controls:** Date range control (`order_date`), drop-downs for `region`, `category`, `customer_status` |
| Row 1 | **6 scorecards:** Net revenue, Gross margin, Discount rate, Orders, Avg order value, Loss-making lines % |
| Row 2 left | **Trend:** combo chart, `order_month` on the x-axis, bars = Net revenue, line = Gross margin (right axis) |
| Row 2 right | **Trend:** line chart of Discount rate by `order_month` |
| Row 3 left | **Breakdown 1:** horizontal bar, Gross margin by `store_name`, sorted ascending |
| Row 3 right | **Breakdown 2:** horizontal bar, Gross margin by `category`, sorted ascending |

## 4. Design principles to apply (Week 4)
- One message per chart: give each chart a title that states the takeaway (for example "Margin falls as discounting steps up").
- One accent colour for the story (green), one warning colour (red) for the two outlier stores; grey for everything else.
- Sorted bars, direct labels, no 3-D, no gridline clutter, consistent number formats.
- The most important numbers top-left; filters grouped together, never scattered.

## 5. Publish
1. **Share > Manage access > Anyone with the link can view.**
2. Copy the link, paste it into the README under "Dashboard", and add it to your LMS submission.
3. Take a screenshot, save it as `reports/dashboard.png` (replacing the preview), commit and push.
