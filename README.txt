TREND INTELLIGENCE V17 - Mutual Fund, Stock & ETF Research Screener
=====================================================================

QUICK START (Windows 10/11) - only two files
  1. Extract the whole ZIP to a normal folder (for example Documents\TrendIntelligence).
     Do not run it from inside the ZIP.
  2. Double-click 1_INSTALL.bat   (once)
       - installs Python 3.12 if it is missing, and all packages (2-5 minutes, internet needed)
       - creates the "Trend Intelligence" icon on your Desktop
       - schedules an automatic research refresh every day at 08:30
  3. Double-click 2_START.bat   (every day) - or the Desktop icon
       - starts the app and opens the dashboard in your browser
       - keep the black window open while you work
  4. Open the "User Guide" page first. It explains every page in simple English.
     The first data load takes about 2-5 minutes; after that it is instant for the rest of the day.

FILES
  1_INSTALL.bat                 install everything + Desktop icon + daily refresh (run once; safe to run again)
  2_START.bat                   start the app and open the dashboard (same as the Desktop icon)
  tools\TEST_CONNECTION.bat     checks AMFI, MFAPI, mfnav.in, Kuvera, Yahoo and NSE from your internet
  tools\DAILY_REFRESH.bat       runs the daily research job now (it also runs by itself at 08:30)
  tools\INSTALL_REPAIR.bat      reinstalls the software if something breaks (your data is kept)
  tools\RUN_TESTS.bat           runs the automated tests
  tools\UNINSTALL.bat           removes the daily task, Desktop icon and software environment (keeps data)
  docs\USER_GUIDE.md            how to use every page (simple English)
  docs\METHODOLOGY.md           exact formulas, verification rules and rating method
  docs\LIMITATIONS.md           what is not connected and known limits - please read
  docs\TEST_REPORT.md           what was tested and what was not
  docs\CHANGELOG.md             version history

YOUR DATA
  data\research.db   daily research history, watchlist and alerts
  reports\<date>\    daily Excel and PDF reports
  config\            your settings
  logs\              diagnostics logs
  feeds\             place permitted Value Research / Morningstar / ACE MF / Advisorkhoj exports here

IMPORTANT
  This is a research tool, not investment advice. Past performance does not guarantee future results.
  Mutual fund investments are subject to market risks. Value Research, Morningstar, ACE MF and Advisorkhoj are
  not connected automatically (they are paid services) - see docs\LIMITATIONS.md.
  Use only figures marked "Verified" when you speak to clients.
