// CSTL main menu entries. Written from scratch for CSTL.
// Menu set matches the Dec 20, 2026 verified menu: Train, Queue Coach,
// Drills, Tracker, Settings, Quit. Custom modes live behind the Drills
// console submenu, not as extra menu buttons.
// No website button entry: Route A OpenURL was tested Dec 20 and did
// nothing in GoldSrc. The froghouserecords.com/cstl text in the menu art
// is art, not a button, until a real click route passes a human test.
// Commands marked PLACEHOLDER are registered by CSTL plugins or wired at
// Gate 1 testing on Sam's PC. Do not ship a button that does nothing.
"GameMenu"
{
	"1"
	{
		"label" "Train"
		"command" "CreateMultiplayerGame"
	}
	"2"
	{
		"label" "Queue Coach"
		"command" "cstl_queue_coach"
	}
	"3"
	{
		"label" "Drills"
		"command" "cstl_drills"
	}
	"4"
	{
		"label" "Tracker"
		"command" "cstl_tracker"
	}
	"5"
	{
		"label" "Settings"
		"command" "OptionsDialog"
	}
	"6"
	{
		"label" "Quit"
		"command" "Quit"
	}
}
