# Demo video script (under 3 minutes, English voice-over)
0:00 Problem: barbers cannot answer messages while cutting hair; customers book elsewhere.
0:20 Show business.json (name, hours, services). One file configures a new shop.
0:35 Telegram chat in Dutch: "Hoi, ik wil morgen een knipbeurt rond 15:00". Bot checks availability and offers real slots.
1:15 Customer confirms name; booking made; owner receives a Telegram notification.
1:40 Second customer asks for the same slot: bot refuses and offers alternatives (double-booking prevented in code).
2:00 Architecture slide: Telegram -> agent loop -> Nebius Token Factory (function calling) -> calendar tools (SQLite) -> owner alert.
2:25 Tests: 7 passing; model proposes, code validates.
2:45 Close: MIT licence, repo link.
