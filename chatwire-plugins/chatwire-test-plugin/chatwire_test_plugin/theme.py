"""Test Neon theme — bright green on black, for visual verification."""

SCHEMES = [
    {
        "name": "test-neon",
        "label": "Test Neon",
        "isLight": False,
        "swatch": "#00ff41",
    },
]

CSS = """\
/* -- test-neon ------------------------------------------------------------ */
[data-theme="test-neon"] {
  /* shadcn standard ------------------------------------------------------- */
  --background:                  0 0% 5%;
  --foreground:                  0 0% 95%;
  --card:                        0 0% 8%;
  --card-foreground:             0 0% 95%;
  --popover:                     0 0% 8%;
  --popover-foreground:          0 0% 95%;
  --primary:                     135 100% 50%;
  --primary-foreground:          0 0% 5%;
  --secondary:                   0 0% 14%;
  --secondary-foreground:        0 0% 95%;
  --muted:                       0 0% 10%;
  --muted-foreground:            0 0% 55%;
  --accent:                      135 100% 50%;
  --accent-foreground:           0 0% 5%;
  --destructive:                 0 72% 60%;
  --destructive-foreground:      0 0% 95%;
  --border:                      0 0% 18%;
  --input:                       0 0% 18%;
  --ring:                        135 100% 50%;
  /* sidebar --------------------------------------------------------------- */
  --sidebar:                     0 0% 8%;
  --sidebar-foreground:          0 0% 95%;
  --sidebar-primary:             135 100% 50%;
  --sidebar-primary-foreground:  0 0% 5%;
  --sidebar-accent:              0 0% 14%;
  --sidebar-accent-foreground:   0 0% 95%;
  --sidebar-border:              0 0% 18%;
  --sidebar-ring:                135 100% 50%;
  /* Chatwire-specific ----------------------------------------------------- */
  --msg-me:                      135 40% 12%;
  --msg-them:                    0 0% 10%;
  --msg-sms:                     135 60% 40%;
  --msg-sms-text:                0 0% 5%;
  --sidebar-bg:                  0 0% 8%;
  --success:                     135 100% 50%;
  --warning:                     38 90% 60%;
  --info:                        200 70% 55%;
}
"""
