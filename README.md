# 🍅 Enhanced Pomodoro Timer

A feature-rich desktop Pomodoro timer built with Python and Tkinter, designed to improve focus, track productivity, and analyze work habits through session logs, distraction tracking, and visual statistics.

## ✨ Overview

**Enhanced Pomodoro Timer** is more than a simple countdown app.  
It combines the classic Pomodoro technique with:

- session tracking
- productivity self-rating
- distraction logging
- persistent settings
- SQLite-based history
- daily / weekly / monthly analytics
- desktop notifications
- sound alerts

The goal of this project is to provide a practical productivity tool while also demonstrating skills in:

- Python desktop application development
- GUI design with Tkinter
- SQLite database integration
- JSON-based configuration management
- testing with Pytest
- data analysis with Pandas and Matplotlib

---

## 🚀 Features

### 🕒 Core Timer Features
- Classic **Pomodoro workflow**
  - Work session
  - Short break
  - Long break
- Start, pause, resume, and stop controls
- Automatic transition between work and break sessions
- Long break after every 4 work sessions
- Real-time timer display
- Progress bar for active session

### 📊 Productivity Tracking
- Logs completed work sessions into a local SQLite database
- Tracks:
  - session type
  - duration
  - productivity rating
  - optional notes
  - distractions count
- Daily and weekly productivity goals

### 🧠 Session Feedback
- At the end of each work session, the user can rate productivity
- Optional notes can be added after a session
- Motivational feedback is shown after completion

### 🚫 Distraction Logging
- Log distractions during focus sessions
- Categorize distractions such as:
  - Social Media
  - Phone
  - Email
  - Noise
  - People
  - Hunger/Thirst
  - Other

### 📈 Analytics & Reports
- Daily analysis
- Weekly analysis
- Monthly analysis
- Visual charts using Matplotlib:
  - productivity trend
  - rating distribution
  - session distribution
  - daily work hours

### ⚙️ Settings & Customization
- Adjustable work duration
- Adjustable short break duration
- Adjustable long break duration
- Daily goal configuration
- Weekly goal configuration
- Theme selection
- Sound selection
- Persistent settings stored in JSON

### 🔔 Notifications & Sounds
- Desktop notifications via `plyer`
- Sound alerts for:
  - session start
  - session completion
  - break completion

---

## 🖼️ Application Screens / Functional Areas

The application includes the following main areas:

- **Main Timer Window**
  - current session label
  - countdown timer
  - progress bar
  - session controls

- **Quick Actions**
  - start short break
  - start long break
  - log distraction

- **Analytics Panel**
  - daily, weekly, monthly reports
  - statistics window
  - visual charts

- **Settings Window**
  - timer settings
  - goal settings
  - theme selection
  - sound selection

---

## 🛠️ Tech Stack

### Language
- Python 3.8+

### GUI
- Tkinter

### Data Storage
- SQLite
- JSON

### Analysis / Visualization
- Pandas
- Matplotlib

### Notifications
- Plyer

### Testing
- Pytest
- Pytest-Cov

---

## 📁 Project Structure

```
EnhancedPomodoro/
│
├── src/
│   ├── enhanced_pomodoro.py
│   └── __init__.py
│
├── tests/
│   ├── test_database.py
│   ├── test_pomodoro.py
│   └── __init__.py
│
├── build.spec
├── complete.wav
├── distractions_log.json
├── notification.wav
├── pomodoro_data.db
├── pomodoro_settings.json
├── pytest.ini
├── README.md
├── requirements.txt
└── setup.py
```

---

## ⚡ Installation

### 1. Clone the repository

```
git clone https://github.com/jafarhasanli/enhanced-pomodoro.git
cd enhanced-pomodoro
```

### 2. Create a virtual environment

#### Windows

```
python -m venv .venv
.venv\Scripts\activate
```

#### Linux / macOS

```
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```
pip install -r requirements.txt
```

---

## ▶️ Running the Application

Run the app with:

```
python src/enhanced_pomodoro.py
```

If all dependencies are installed correctly, the GUI window should open.

---

## 🧪 Running Tests

Run all tests:

```
pytest -v
```

Run tests with coverage:

```
pytest --cov=src --cov-report=html
```

After running coverage, an HTML report will be generated.

---

## 📦 Building an Executable

This project includes a `build.spec` file for PyInstaller.

### Install PyInstaller

```
pip install pyinstaller
```

### Build the executable

```
pyinstaller build.spec
```

The generated executable will appear in the `dist/` directory.

---

## 💾 Data Files

The application uses the following local files:

### `pomodoro_data.db`

SQLite database containing:

* completed sessions
* goals
* session history data

### `pomodoro_settings.json`

Stores user preferences such as:

* work duration
* break durations
* daily goal
* weekly goal
* theme
* sound

### `distractions_log.json`

Stores distraction entries with:

* timestamp
* type
* description
* session count

---

## 🧱 Database Schema

### `sessions`

Stores completed session history.

Fields:

* `id`
* `start_time`
* `end_time`
* `session_type`
* `duration`
* `productivity_rating`
* `notes`
* `distractions_count`

### `goals`

Stores goal tracking data.

Fields:

* `id`
* `date`
* `goal_type`
* `target`
* `achieved`

### `team_sessions`

Reserved for future multi-user or team productivity tracking.

Fields:

* `id`
* `user_id`
* `session_date`
* `session_count`
* `productivity_rating`

---

## 🔍 How It Works

### Work Session Flow

1. User clicks **Start Work Session**
2. Timer begins countdown
3. Progress bar updates in real time
4. At the end of the session:

   * completion sound plays
   * desktop notification appears
   * user rates productivity
   * optional notes are collected
   * session is saved to the database
5. App automatically starts:

   * short break, or
   * long break after every 4 work sessions

### Break Session Flow

1. User enters short or long break
2. Timer counts down
3. At break completion:

   * notification is shown
   * app resets to ready state

---

## 🎯 Use Cases

This application is useful for:

* students managing focused study sessions
* developers tracking coding productivity
* remote workers organizing deep work
* anyone trying to reduce distractions
* users who want a local productivity tool without cloud dependency

---

## ✅ Current Strengths

* Functional desktop GUI
* Persistent settings and session history
* Analytics integrated into the app
* Distraction awareness feature
* Basic test coverage
* Build support with PyInstaller

---

## ⚠️ Known Limitations

* GUI and business logic are currently in the same main file
* No cloud sync
* No calendar integration
* No user authentication
* No tray/background mode
* Sound handling may behave differently depending on OS and installed audio support

---

## 🧠 Possible Future Improvements

Here are strong next steps for the project:

### Architecture

* split GUI and core logic into separate modules
* separate storage layer from application logic
* add a proper configuration manager

### Features

* streak tracking
* task list integration
* export to CSV / Excel
* session tagging
* custom motivational quotes
* focus statistics dashboard
* tray icon / minimize to tray
* dark/light theme refinement

### Advanced

* REST API backend version
* sync across devices
* team/shared productivity board
* web version
* mobile companion app

---

## 📚 Learning Value

This project demonstrates practical experience with:

* object-oriented Python
* GUI application structure
* local persistence
* test writing
* analytics dashboard concepts
* user interaction design in desktop applications

It is also a solid portfolio project because it combines:

* software engineering
* usability
* persistence
* analytics
* testing

---

## 🤝 Contributing

Contributions are welcome.

Possible contribution areas:

* UI improvements
* code refactoring
* test coverage expansion
* packaging / deployment
* bug fixes
* new productivity features

Suggested workflow:

1. Fork the repository
2. Create a new branch
3. Make changes
4. Run tests
5. Submit a pull request

---

## 🐛 Bug Reports

If you find a bug, open an issue including:

* operating system
* Python version
* steps to reproduce
* expected result
* actual result
* screenshot or error message if available

---

## 📄 License

You can use the MIT License for this project if you plan to open-source it publicly.

Example:

```
MIT License
```

If you want, you can later add a `LICENSE` file to the repository.

---

## 👤 Author

**Jafar Hasanli**

Computer Science student focused on:

* software engineering
* productivity systems
* automation tools
* scalable applications

GitHub: `https://github.com/jafarhasanli`

---

## 🌟 Why This Project Matters

This project is not just a timer.
It is a practical productivity assistant that turns a simple Pomodoro concept into a more complete focus-tracking system.

It helps users answer questions like:

* How much did I really work today?
* How productive were my sessions?
* What distractions interrupt me most?
* Am I reaching my weekly focus goals?

That makes it both a useful daily tool and a strong showcase project.

---

## 🍅 Final Note

Built to combine **focus, discipline, analytics, and self-awareness** into one desktop application.

If you find this project useful, consider starring the repository.