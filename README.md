# Sleep Tracker

A hand-collected dataset of my sleep and how my day goes. Every morning I read last night's sleep off my Fitbit app and type it into the CSV myself, then finish the rest of the row later the same day. Recording started on 31 October 2026.

## Main question

How does sleep and work affect my mood, and how do my behaviours affect my sleep?

## The data

The data is in `my_data.csv`. Each row is one day: last night's sleep plus what happens on the day I wake up. Every row is recorded on that same day, never later.

### Data dictionary

| Column | Type | Units / format | How I measure it |
| --- | --- | --- | --- |
| `date` | date | YYYY-MM-DD | The day I woke up and recorded the row. Last night's sleep is recorded under this date. |
| `bedtime` | time | HH:MM (24h) | Time my Fitbit app shows I fell asleep, read from the app in the morning. |
| `wake_time` | time | HH:MM (24h) | Time my Fitbit app shows I woke up, read from the app in the morning. |
| `hours_slept` | decimal | hours, 1 d.p. | Total time asleep shown in the Fitbit app (excluding time awake), converted to decimal hours. For example, 7 h 30 min = 7.5 and 3 h 23 min = 3.4. |
| `mood` | integer | 1-5 | My own rating at midday: 1 = very low, 2 = low, 3 = okay, 4 = good, 5 = great. |
| `worked` | categorical | y / n | Whether I work a shift on the date of the row. |
| `caffeine_after_noon` | categorical | y / n | Whether I have any caffeine after 12:00 on the date of the row. |

### Collection rules

These are fixed from day one and do not change:

- One row per day, recorded on the day I wake up. I fill in the sleep values in the morning, mood at midday, and `worked` and `caffeine_after_noon` once the day's events are known (in the evening at the latest).
- I read the sleep values off the Fitbit app by hand and type them in. I never export, download or use the Fitbit API to get data.
- No backfilling. If I forget a day, that row is left out rather than filled in later.
- Times use 24-hour format with leading zeros (`02:37`, `07:15`). Dates use ISO format (`2026-10-31`).
- `hours_slept` is always written to 1 decimal place.
- Mood is always rated at midday, using the same 1-5 scale.
- No spaces after commas in the CSV.
- If I fall asleep after midnight, bedtime is still the time I fell asleep (for example, `02:37`), and date is still the day I woke up.

Example row:

```text
date,bedtime,wake_time,hours_slept,mood,worked,caffeine_after_noon
2026-11-01,23:40,07:20,7.0,4,y,n
```

## How I collected the data

Each morning I open the Fitbit app, read the sleep start time, wake time and time asleep, and write them in my CSV straight away. At midday I rate my mood. In the evening I add whether I worked and whether I had caffeine after noon, then commit and push the finished row the same day.

## Photos of me collecting the data

This is the Fitbit sleep screen I check in the morning before entering the sleep values into my CSV. It shows 3 hours 15 minutes of sleep, which is recorded as 3.3 hours in the data.

![Fitbit sleep screen used to collect the sleep duration](DataImages/fitbit-sleep-screen.png)

## Analysis and menu

`load_sleep_data.py` validates the CSV and creates a SQLite database named `sleep_log.db`. `analyse_sleep_data.py` then loads the table into a pandas DataFrame with:

```python
df = pd.read_sql("SELECT * FROM sleep_log ORDER BY date", conn)
```

To run the analysis:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python load_sleep_data.py
.venv/bin/python analyse_sleep_data.py
```

There is also a simple menu for exploring the data:

```bash
.venv/bin/python sleep_menu.py
```

It lets the user add a validated row, regenerate the graphs, or run simple analysis queries. Press Enter in the main menu to exit. A row is only saved when all fields are valid, and the database is rebuilt automatically after saving it.

## Questions and what the data told me

I used 20 days, from 31 October to 19 November 2026. The average sleep duration was 6.30 hours and the average mood was 3.70 out of 5.

### Does more sleep go with a better mood?

It did in this small sample. Sleep and mood had a correlation of **0.83**. Nights linked to mood scores of 2 averaged 4.13 hours, while nights linked to mood scores of 5 averaged 8.25 hours.

### Are work days different from non-work days?

On the 15 work days, average sleep was **5.90 hours** and average mood was **3.53**. On the five non-work days, average sleep was **7.50 hours** and average mood was **4.20**.

### Does caffeine after noon make a difference?

Afternoon caffeine was recorded on eight days. Those days averaged **4.53 hours** of sleep and mood **2.75**, compared with **7.48 hours** and **4.33** on the 12 days without afternoon caffeine. All six nights with less than five hours of sleep also had afternoon caffeine recorded.

These results only describe this small self-collected sample. They do not prove that work or caffeine caused the changes. For example, work days may also have earlier wake times or other pressures.

## Graphs

![Sleep duration and mood over time](DataImages/sleep_and_mood_over_time.png)

![Work-day comparison](DataImages/workday_comparison.png)

![Sleep duration distribution](DataImages/sleep_distribution.png)

![Sleep and mood relationship](DataImages/sleep_mood_relationship.png)

## Reflection on collecting the data

For a short test, this worked well. The routine was simple enough to keep up with because I only had to check the Fitbit in the morning and fill in the rest of the row later that day. It was useful because it made the differences between shorter and longer nights easier to see instead of just guessing.

The main limitation is that the dataset is still small, and mood is my own rating, so it will not be exact. I also cannot say that caffeine or work caused the changes just from these rows. I would keep collecting for longer and possibly add other things that affect sleep, such as exercise or stress, to see whether the pattern stays the same.
