# Complete UI/UX Design Prompt for JobHunting Application

## Project Overview

**Application Name:** JobHunting
**Platform:** Desktop Application (macOS/Windows/Linux)
**Purpose:** AI-powered job search aggregation platform that scrapes 30+ job boards, provides intelligent CV optimization, application tracking, and job market analytics.

**Target Users:** Job seekers (software developers, civil engineers, freelancers, digital marketers) who want to automate and optimize their job search across multiple platforms.

---

## Design System & Brand Guidelines

### Color Palette

**Primary Colors:**
- Primary: `#6366f1` (Indigo) - Main brand color for buttons, links, active states
- Primary Hover: `#4f46e5` (Darker indigo)
- Primary Light: `#a5b4fc` (Light indigo for backgrounds, badges)
- Primary Gradient: Linear gradient from `#6366f1` to `#8b5cf6` (purple tint)

**Semantic Colors:**
- Success: `#10b981` (Green) - Completed, accepted, positive metrics
- Warning: `#f59e0b` (Amber) - Pending actions, partial matches
- Error: `#ef4444` (Red) - Failed, rejected, missing requirements
- Info: `#3b82f6` (Blue) - Informational, neutral status

**Neutral Colors (Light Theme):**
- Background Primary: `#f8fafc`
- Background Secondary: `#ffffff`
- Background Tertiary: `#f1f5f9`
- Text Primary: `#0f172a`
- Text Secondary: `#475569`
- Text Muted: `#94a3b8`
- Borders: `#e2e8f0`

**Neutral Colors (Dark Theme):**
- Background Primary: `#0f172a`
- Background Secondary: `#1e293b`
- Background Tertiary: `#334155`
- Text Primary: `#f1f5f9`
- Text Secondary: `#cbd5e1`
- Text Muted: `#64748b`
- Borders: `#334155`

### Typography

- **Headings:** Inter or SF Pro Display (Bold/Semibold)
  - H1: 32px, Bold, Line height 1.2
  - H2: 24px, Semibold, Line height 1.3
  - H3: 20px, Semibold, Line height 1.4
  - H4: 16px, Semibold, Line height 1.5

- **Body Text:** Inter or SF Pro Text (Regular/Medium)
  - Body Large: 16px, Regular, Line height 1.6
  - Body: 14px, Regular, Line height 1.5
  - Body Small: 12px, Regular, Line height 1.4
  - Caption: 11px, Medium, Line height 1.3

### Spacing System (8px Grid)
- xs: 4px
- sm: 8px
- md: 16px
- lg: 24px
- xl: 32px
- 2xl: 48px
- 3xl: 64px

### Border Radius
- Small (inputs, badges): 8px
- Medium (cards, buttons): 12px
- Large (panels, dialogs): 16px
- Full (avatars, pills): 9999px

### Shadows
- Shadow XS: `0 1px 2px rgba(0,0,0,0.05)`
- Shadow SM: `0 1px 3px rgba(0,0,0,0.1)`
- Shadow MD: `0 4px 6px rgba(0,0,0,0.1)`
- Shadow LG: `0 10px 15px rgba(0,0,0,0.1)`
- Shadow XL: `0 20px 25px rgba(0,0,0,0.15)`
- Shadow Glow: `0 0 20px rgba(99,102,241,0.3)` (for focus states)

### Design Style
- **Glassmorphism:** Use semi-transparent backgrounds with subtle blur effects for sidebar and elevated panels
- **Neumorphism:** Subtle inner shadows on inputs and pressed buttons
- **Modern Flat:** Clean, minimal icons with consistent stroke weights
- **Card-based Layout:** Information grouped in rounded cards with shadows

---

## Application Layout Structure

### Main Window (1440x900px minimum, responsive)

```
+---------------------------------------------------------------------+
| Menu Bar (File, View, Tools, Help)                                   |
+---------------------------------------------------------------------+
| Toolbar (Quick actions: Search, CV Optimizer, Applications, Settings)|
+--------------+------------------------------------------------------+
|              |                                                       |
|   SIDEBAR    |              MAIN CONTENT AREA                        |
|   (280px)    |              (Stacked Views)                         |
|              |                                                       |
|  +--------+  |  +-------------------------------------------------+ |
|  |User    |  |  |                                                 | |
|  |Card    |  |  |   View content changes based on                 | |
|  +--------+  |  |   selected navigation item                      | |
|              |  |                                                 | |
|  +--------+  |  |   - Dashboard                                   | |
|  |Nav     |  |  |   - Job Search                                  | |
|  |Buttons |  |  |   - Applications                                | |
|  |        |  |  |   - Analytics                                   | |
|  +--------+  |  |   - CV Optimizer                                | |
|              |  |                                                 | |
|  +--------+  |  +-------------------------------------------------+ |
|  |Quick   |  |                                                       |
|  |Stats   |  |                                                       |
|  +--------+  |                                                       |
|              |                                                       |
|  +--------+  |                                                       |
|  |Status  |  |                                                       |
|  +--------+  |                                                       |
+--------------+------------------------------------------------------+
| Status Bar (Search progress, connection status, last sync)           |
+---------------------------------------------------------------------+
```

---

## PAGE 1: Sidebar Navigation (Fixed, Always Visible)

### Design Specifications

**Container:**
- Width: 280px (fixed)
- Height: 100% (minus toolbar and status bar)
- Background: Dark glassmorphism (`#1e293b` with 95% opacity, 10px blur)
- Border-right: 1px solid `#334155`
- Padding: 24px 16px

### Component 1: User Mini Card (Top)

**Layout:**
- Horizontal flex: Avatar + User Info
- Background: Glassmorphic card (`rgba(255,255,255,0.05)`)
- Border-radius: 12px
- Padding: 16px
- Margin-bottom: 24px

**Elements:**
- **Avatar Circle:** 48x48px, rounded full, gradient background (`#6366f1` to `#8b5cf6`), user initials in white (18px, bold)
- **User Name:** 14px, semibold, white (`#f1f5f9`), truncate with ellipsis
- **User Email:** 12px, regular, muted (`#94a3b8`), truncate with ellipsis
- **Edit Button:** Small icon button (pencil icon), appears on hover, positioned top-right

**States:**
- Default: As described
- Hover: Slight brightness increase, edit button visible
- Empty/Guest: Show "Set up profile" link instead of email

---

### Component 2: Navigation Buttons

**Layout:**
- Vertical stack with 4px gap
- Margin-bottom: 24px

**Button Specifications (5 buttons):**
1. Dashboard (Home icon)
2. Jobs (Search icon)
3. Applications (Clipboard icon)
4. Analytics (Chart icon)
5. CV Optimizer (Document icon)

**Each Button:**
- Height: 48px
- Border-radius: 10px
- Padding: 12px 16px
- Display: Flex row (icon + label)
- Icon: 20x20px, left-aligned
- Label: 14px, medium weight
- Gap between icon and label: 12px

**Button States:**
- **Default:** Background transparent, text `#94a3b8`
- **Hover:** Background `rgba(99,102,241,0.1)`, text `#f1f5f9`, smooth transition 200ms
- **Active/Selected:** Background `rgba(99,102,241,0.2)`, text `#a5b4fc`, left border 3px primary color, font weight semibold

**Visual Indicator:**
- Badge on "Applications" button showing count of pending applications (small red dot or number badge)

---

### Component 3: Quick Stats Section

**Header:**
- "Quick Stats" label: 11px, uppercase, letter-spacing 1px, color `#64748b`
- Margin-bottom: 12px

**Stats Grid:**
- 2x2 grid layout
- Gap: 8px
- 4 stat cards

**Each Stat Card:**
- Background: `rgba(255,255,255,0.03)`
- Border: 1px solid `rgba(255,255,255,0.05)`
- Border-radius: 8px
- Padding: 12px
- Cursor: pointer (links to relevant view)

**Card Content:**
- **Number:** 20px, bold, white
- **Label:** 11px, regular, muted (`#64748b`)
- **Trend indicator:** Small arrow up/down with color (green/red)

**Stats Displayed:**
1. Jobs Found (Search icon)
2. Applications (Send icon)
3. Interviews (Calendar icon)
4. Bookmarks (Bookmark icon)

---

### Component 4: Scraping Status Indicator

**Position:** Bottom of sidebar
**Container:**
- Padding: 16px
- Background: `rgba(255,255,255,0.03)`
- Border-radius: 8px
- Border: 1px solid `rgba(255,255,255,0.05)`

**Elements:**
- **Status Dot:** 8px circle with glow effect
  - Idle: `#64748b` (grey)
  - Active: `#3b82f6` (blue) with pulse animation
  - Success: `#10b981` (green)
  - Error: `#ef4444` (red)
- **Status Text:** 12px, muted, "Ready" / "Searching..." / "Found 45 jobs" / "Error"
- **Progress Bar (when active):** Thin (4px) horizontal bar below text, indeterminate animation

---

## PAGE 2: Dashboard View

### Purpose
Welcome screen with quick actions and overview of job search activity.

### Layout Structure
```
+-----------------------------------------------------------------+
| Welcome Header Section                                           |
+-----------------------------------------------------------------+
| Quick Actions Cards (3-4 cards)                                  |
+-----------------------------------------------------------------+
| Activity Summary (2 columns)                                     |
| +---------------------+ +-------------------------------------+ |
| | Recent Activity     | | Job Market Insights                 | |
| | Timeline            | | Mini Charts                         | |
| +---------------------+ +-------------------------------------+ |
+-----------------------------------------------------------------+
```

### Section 1: Welcome Header

**Container:**
- Full width
- Padding: 32px
- Background: Gradient card (`#6366f1` to `#8b5cf6` at 15 degree angle)
- Border-radius: 16px
- Margin-bottom: 24px

**Content:**
- **Greeting:** "Good morning, [First Name]!" - 28px, bold, white
- **Subtitle:** "Here's your job search summary" - 16px, regular, white/80%
- **Date:** Current date formatted - 14px, regular, white/60%
- **Decorative:** Abstract geometric shapes or job-related illustration (right side)

---

### Section 2: Quick Action Cards

**Layout:**
- Horizontal flex, 4 cards
- Gap: 16px
- Margin-bottom: 24px

**Each Card:**
- Flex: 1 (equal width)
- Height: 120px
- Background: White (light) / `#1e293b` (dark)
- Border-radius: 12px
- Shadow: MD
- Padding: 20px
- Cursor: pointer
- Hover: Scale 1.02, shadow LG, transition 200ms

**Card Content:**
- **Icon:** 32x32px, contained in 48px circle with light primary background
- **Title:** 14px, semibold, margin-top 12px
- **Description:** 12px, muted, margin-top 4px

**4 Quick Actions:**
1. **Start New Search** - Search icon, "Find jobs across 30+ platforms"
2. **Optimize CV** - Document icon, "Tailor your CV for specific jobs"
3. **Track Applications** - Kanban icon, "Manage your application pipeline"
4. **View Analytics** - Chart icon, "See job market insights"

---

### Section 3: Activity Summary

**Layout:** 2 columns, 60/40 split, gap 24px

#### Left Column: Recent Activity Timeline

**Card Container:**
- Background: Card style
- Border-radius: 16px
- Padding: 24px

**Header:**
- Title: "Recent Activity" - 18px, semibold
- "View All" link - 14px, primary color, right-aligned

**Timeline Items:**
- Vertical list with left border (2px, light grey)
- Each item has:
  - **Dot:** 8px circle on the border line (color-coded by type)
  - **Content:** Right of line, padding-left 16px
  - **Time:** "2 hours ago" - 11px, muted, right-aligned
  - **Title:** "Applied to Senior Developer at Google" - 14px, regular
  - **Icon badge:** Small icon indicating type (applied, interview, response)

**Activity Types:**
- Applied (blue)
- Got Response (green)
- Interview Scheduled (purple)
- New Job Match (amber)

---

#### Right Column: Job Market Insights

**Card Container:**
- Background: Card style
- Border-radius: 16px
- Padding: 24px

**Mini Stats Row:**
- 2 mini stat cards side by side
- "Jobs This Week: 1,247" with trend arrow
- "Avg Salary: $95K" with comparison

**Mini Chart:**
- Small area chart (120px height)
- Shows job postings trend over last 7 days
- Primary color fill with gradient fade
- X-axis: Day labels (Mon, Tue, Wed...)
- Hover: Show exact value tooltip

**Top Skills in Demand:**
- Horizontal bar mini-chart
- Top 5 skills with relative bars
- Skill name on left, count on right

---

## PAGE 3: Job Search View (Main Functionality)

### Purpose
Search for jobs and view results with detailed job information panel.

### Layout Structure
```
+-----------------------------------------------------------------+
| Advanced Search Widget (Collapsible)                             |
+-----------------------------------------------------------------+
| Results Header (count, sort, view toggle)                        |
+----------------------------------+------------------------------+
|                                  |                               |
|     Job Results Table            |     Job Details Panel         |
|     (Scrollable list)            |     (Selected job info)       |
|                                  |                               |
|     +--------------------+       |     +--------------------+   |
|     | Job Card 1         |       |     | Company Header     |   |
|     +--------------------+       |     +--------------------+   |
|     | Job Card 2         |       |     | Quick Actions      |   |
|     +--------------------+       |     +--------------------+   |
|     | Job Card 3         |       |     | Info Cards Grid    |   |
|     +--------------------+       |     +--------------------+   |
|     | ...                |       |     | Description        |   |
|     +--------------------+       |     +--------------------+   |
|                                  |     | Requirements       |   |
|                                  |     +--------------------+   |
|                                  |                               |
+----------------------------------+------------------------------+
```

### Section 1: Advanced Search Widget

**Container:**
- Full width card
- Background: Card style with subtle gradient top border (3px, primary gradient)
- Border-radius: 16px
- Padding: 24px
- Shadow: MD
- Margin-bottom: 16px

#### Basic Search Row

**Layout:** Horizontal flex with gap 12px

**Keywords Input:**
- Flex: 2
- Height: 48px
- Placeholder: "Job title, keywords, or company..."
- Left icon: Search
- Border-radius: 10px
- Focus: Primary border with glow

**Location Input:**
- Flex: 1
- Height: 48px
- Placeholder: "City, state, or remote"
- Left icon: Location pin
- Autocomplete dropdown on focus

**Search Button:**
- Width: 140px
- Height: 48px
- Background: Primary gradient
- Text: "Search Jobs" - 14px, semibold, white
- Icon: Search, left of text
- Hover: Darken, scale 1.02
- Active: Scale 0.98

**Advanced Toggle:**
- Text link: "Advanced filters" with chevron icon
- Position: Below search row, left-aligned
- Chevron rotates 180 degrees when expanded

---

#### Advanced Filters Section (Collapsible)

**Container:**
- Margin-top: 16px
- Padding-top: 16px
- Border-top: 1px dashed border color
- Animate: Smooth height expand/collapse (300ms ease)

**Layout:** 3-column grid, gap 24px

**Column 1: Job Filters**

- **Job Type** (Label + Checkboxes)
  - [ ] IT / Programming
  - [ ] Civil Engineering
  - [ ] Freelance
  - [ ] Digital Marketing
  - [ ] Other

- **Employment Type** (Label + Radio buttons)
  - ( ) Full-time
  - ( ) Part-time
  - ( ) Contract
  - ( ) Freelance
  - ( ) Internship

**Column 2: Location & Remote**

- **Remote Preference** (Toggle button group)
  - [All] [Remote] [Hybrid] [On-site]
  - Selected: Primary background, white text
  - Unselected: Grey background

- **Experience Level** (Dropdown)
  - Options: Entry Level, Mid Level, Senior, Lead, Executive

- **Date Posted** (Dropdown)
  - Options: Last 24 hours, Last week, Last month, Any time

**Column 3: Salary & Sources**

- **Salary Range** (Dual slider with inputs)
  - Currency dropdown: USD, EUR, GBP, INR, AED (14 total)
  - Range slider: $0 - $500K
  - Two inputs showing min/max values
  - Display: "$50K - $150K /year"

- **Job Sources** (Multi-select with search)
  - Search input to filter sources
  - Categorized list:
    - Major Platforms (7)
    - Regional (7)
    - Freelance (5)
    - Tech-Focused (5)
    - Remote (4)
  - "Select All" / "Clear All" buttons

---

#### Search Presets Bar

**Layout:** Horizontal scroll of preset chips

**Preset Chip:**
- Background: Light grey
- Border-radius: full (pill shape)
- Padding: 6px 12px
- Text: 12px, medium
- Hover: Primary light background
- Click: Loads saved search
- X button on hover to delete

**"+ Save Current"** button at end of list

---

### Section 2: Results Header

**Layout:** Horizontal flex, space-between, align-center
**Height:** 48px
**Margin-bottom:** 12px

**Left Side:**
- Results count: "1,247 jobs found" - 14px, semibold
- Clear filters link (if filters active)

**Right Side:**
- **Sort Dropdown:** "Sort by: Relevance"
  - Options: Relevance, Date (newest), Date (oldest), Salary (high), Salary (low), Match Score
- **View Toggle:** Icon buttons for List/Grid view (optional)

---

### Section 3: Job Results Panel (Left)

**Container:**
- Width: 45% (resizable via splitter)
- Height: Fill remaining
- Background: Subtle background
- Overflow-y: Scroll with custom scrollbar

#### Job Card (List Item)

**Container:**
- Background: Card (white/dark)
- Border-radius: 12px
- Padding: 16px
- Margin-bottom: 8px
- Border: 1px solid transparent
- Cursor: pointer
- Transition: all 200ms

**States:**
- **Default:** As described
- **Hover:** Border primary/10%, shadow SM, slight lift
- **Selected:** Border primary, background primary/5%, left border 3px primary

**Layout:**
```
+-------------------------------------------------+
| [Logo] Company Name              [Bookmark] [Heart] |
|        Job Title (Bold, larger)                 |
|        Location  -  $80K-120K  -  Remote        |
|        -----------------------------------------|
|        [Tag: React] [Tag: Node.js] [+3 more]    |
|        -----------------------------------------|
|        Posted 2 days ago  -  via LinkedIn       |
|        Match: [========  ] 85%                  |
+-------------------------------------------------+
```

**Elements:**
- **Company Logo:** 40x40px, rounded 8px, fallback: initials with gradient
- **Company Name:** 12px, medium, muted
- **Job Title:** 16px, semibold, primary text (truncate 2 lines)
- **Meta Row:** Icons + text, 12px, muted, separated by dots
- **Skill Tags:** Pills, max 3 shown, "+N more" indicator
- **Footer:** Posted date, source platform, match score bar

**Match Score Bar:**
- Height: 4px, border-radius full
- Background: Grey
- Fill: Gradient based on score
  - 80-100%: Green gradient
  - 60-79%: Yellow gradient
  - 0-59%: Orange/red gradient
- Percentage text right of bar

**Bookmark Icon:**
- Outline when not bookmarked
- Filled primary when bookmarked
- Click: Toggle with scale animation

---

### Section 4: Job Details Panel (Right)

**Container:**
- Width: 55% (resizable)
- Height: Fill remaining
- Background: Card
- Border-radius: 16px (left corners only)
- Padding: 24px
- Overflow-y: Scroll

#### Empty State (No job selected)
- Centered content
- Large icon (document with magnifying glass)
- Text: "Select a job to view details"
- Secondary text: "Click on any job from the list"

#### Header Section

**Company Banner:**
- Background: Subtle gradient or company brand color if available
- Height: 80px
- Border-radius: 12px 12px 0 0

**Company Logo:**
- Size: 72x72px
- Position: Overlapping banner (-36px from bottom)
- Border: 4px solid background color
- Border-radius: 12px
- Shadow: MD

**Job Info:**
- **Title:** 24px, bold, margin-top 40px
- **Company:** 16px, medium, primary color (clickable to company page)
- **Location Badge:** Pill with location icon
- **Remote Badge:** If remote - green pill "Remote" or "Hybrid"

---

#### Quick Actions Bar

**Layout:** Horizontal flex, gap 8px, margin: 20px 0

**Apply Button (Primary):**
- Background: Primary gradient
- Text: "Apply Now" with external link icon
- Size: Large (48px height)
- Flex: 1

**Secondary Actions (Icon + Text buttons):**
- Bookmark: "Save"
- Optimize CV: "Tailor CV"
- Hide: "Hide"
- Share: "Share"

**Button Style (Secondary):**
- Background: Transparent
- Border: 1px solid border color
- Text: 14px, medium
- Icon: Left of text
- Hover: Background grey/5%

---

#### Info Cards Grid

**Layout:** 2x2 grid, gap 12px, margin: 20px 0

**Card Style:**
- Background: Background tertiary
- Border-radius: 10px
- Padding: 16px

**4 Info Cards:**

1. **Salary Card**
   - Icon: Money (32px, in light circle)
   - Label: "Salary" - 12px, muted
   - Value: "$80,000 - $120,000" - 16px, semibold
   - Subtitle: "per year - USD" - 11px, muted

2. **Location Card**
   - Icon: Pin
   - Label: "Location"
   - Value: "San Francisco, CA"
   - Subtitle: "Remote-friendly" (if applicable)

3. **Posted Card**
   - Icon: Calendar
   - Label: "Posted"
   - Value: "2 days ago"
   - Subtitle: "Closes in 14 days" (if deadline known)

4. **Match Score Card**
   - Circular gauge (64px)
   - Percentage in center: "85%"
   - Ring color based on score
   - Label below: "Match Score"

---

#### Job Description Section

**Header:** "About this role" - 18px, semibold, with divider line

**Content:**
- Full job description text
- Typography: 14px, regular, line-height 1.7
- Paragraphs with proper spacing
- Bullet points styled nicely
- Links highlighted in primary color

**"Read more" / "Read less"** toggle if description is long (>500 words)

---

#### Requirements Section

**Header:** "Requirements" - 18px, semibold

**Skills Subsection:**
- **Required Skills:** Tags in red/orange if user doesn't have them
- **Preferred Skills:** Tags in yellow/amber
- **Matching Skills:** Tags in green with checkmark

**Tag Style:**
- Padding: 4px 10px
- Border-radius: full
- Font: 12px, medium
- Icon prefix for matching (checkmark) or missing (!)

**Other Requirements:**
- Experience: "5+ years" with icon
- Education: "Bachelor's degree" with icon
- Certifications: List with checkboxes
- Languages: List with proficiency

---

#### Similar Jobs Section (Collapsed by default)

**Header:** "Similar Jobs" - 16px, semibold, with expand chevron

**Mini Job Cards (3-5):**
- Horizontal scroll or vertical list
- Condensed version: Logo + Title + Company + Salary
- Click: Loads that job in the details panel

---

## PAGE 4: Applications Tracker View

### Purpose
Track job applications through the hiring pipeline with Kanban and List views.

### Layout Structure
```
+-----------------------------------------------------------------+
| Header: "Application Tracker"    [List View] [Kanban View]       |
+-----------------------------------------------------------------+
| Filter Bar: [All Statuses] [Date Range] [Search...]              |
+-----------------------------------------------------------------+
|                                                                  |
|   KANBAN BOARD (or LIST VIEW)                                    |
|                                                                  |
|   +---------+ +---------+ +---------+ +---------+ +---------+   |
|   | Applied | |Reviewing| |Interview| |  Offer  | | Decided |   |
|   |   (12)  | |   (5)   | |   (3)   | |   (1)   | |   (8)   |   |
|   +---------+ +---------+ +---------+ +---------+ +---------+   |
|   | Card    | | Card    | | Card    | | Card    | | Card    |   |
|   | Card    | | Card    | |         | |         | | Card    |   |
|   | Card    | |         | |         | |         | | Card    |   |
|   | ...     | |         | |         | |         | | ...     |   |
|   +---------+ +---------+ +---------+ +---------+ +---------+   |
|                                                                  |
+-----------------------------------------------------------------+
```

### Header Section

**Title:** "Application Tracker" - 24px, bold

**View Toggle:**
- Segmented control: [List] [Kanban]
- Selected: Primary background
- Unselected: Grey background

**Add Button:**
- "+ Add Application" - Primary button
- Opens dialog to manually add application

---

### Filter Bar

**Layout:** Horizontal flex, gap 12px, padding 16px, background card

**Elements:**
- **Status Filter:** Dropdown with all statuses
- **Date Range:** Date picker (From - To)
- **Search:** Input with search icon, searches job titles and companies
- **Export Button:** Secondary button "Export" with dropdown (CSV, PDF)

---

### Kanban View

#### Column Design

**Column Container:**
- Width: 280px
- Background: Background tertiary
- Border-radius: 12px
- Margin-right: 16px

**Column Header:**
- Padding: 16px
- Background: Slightly darker
- Border-radius: 12px 12px 0 0
- **Status Name:** 14px, semibold
- **Count Badge:** Pill with number, colored by status
- **Color Strip:** 3px top border in status color

**Column Status Colors:**
- Applied: `#3b82f6` (Blue)
- Reviewing: `#8b5cf6` (Purple)
- Interview Scheduled: `#f59e0b` (Amber)
- Interviewed: `#06b6d4` (Cyan)
- Offer Received: `#10b981` (Green)
- Accepted: `#22c55e` (Bright Green)
- Rejected: `#ef4444` (Red)
- Withdrawn: `#6b7280` (Grey)

**Column Body:**
- Padding: 8px
- Overflow-y: Scroll
- Min-height: 200px
- Drop zone highlighting when dragging

---

#### Application Card (Kanban)

**Container:**
- Background: Card (white/dark)
- Border-radius: 10px
- Padding: 12px
- Margin-bottom: 8px
- Shadow: XS
- Cursor: grab (draggable)
- Transition: all 200ms

**States:**
- **Default:** As described
- **Hover:** Shadow SM, lift
- **Dragging:** Shadow LG, opacity 0.9, rotation slight
- **Drop Target:** Dashed border primary

**Card Content:**
```
+---------------------------------+
| [Logo] Job Title                |
|        Company Name             |
| --------------------------------|
| Applied: Jan 15, 2026           |
| Last contact: 2 days ago        |
| --------------------------------|
| [Interview Badge] Jan 20, 2pm   |
+---------------------------------+
```

**Elements:**
- **Company Logo:** 32x32px, rounded
- **Job Title:** 14px, semibold, truncate 1 line
- **Company:** 12px, muted
- **Applied Date:** 11px, muted with icon
- **Last Contact:** 11px, muted with icon
- **Interview Badge:** If scheduled - amber badge with date/time

**Context Menu (Right-click or ...):**
- Change Status (submenu)
- Add Note
- Schedule Interview
- View Details
- Delete Application

---

### List View

**Table Structure:**

| Column | Width | Content |
|--------|-------|---------|
| Job | 30% | Logo + Title + Company (stacked) |
| Status | 15% | Status badge (colored pill) |
| Applied | 12% | Date formatted |
| Last Update | 12% | Relative time |
| Next Step | 20% | Interview date or action needed |
| Actions | 11% | Icon buttons (view, edit, delete) |

**Row Styles:**
- Alternating backgrounds
- Hover: Highlight row
- Click: Opens detail side panel

---

### Application Detail Panel (Slide-in)

**Trigger:** Click on application card/row

**Panel:**
- Width: 480px
- Slides in from right
- Shadow: XL
- Full height
- Close button (X) top-right

**Sections:**

1. **Header**
   - Job title (24px, bold)
   - Company name (16px, medium, primary)
   - Status badge (large, prominent)
   - "Change Status" dropdown

2. **Timeline**
   - Vertical timeline of all events
   - Applied -> Response -> Interview -> Offer
   - Each event: Date, description, notes
   - "Add Event" button

3. **Documents**
   - CV version used (link to view)
   - Cover letter (link to view)
   - "Attach File" button

4. **Interview Details** (if scheduled)
   - Date & Time
   - Type: Phone/Video/On-site
   - Interviewer names
   - Preparation notes
   - "Add Interview Notes" after

5. **Offer Details** (if offer stage)
   - Salary offered
   - Benefits summary
   - Start date
   - Deadline to respond
   - Accept/Decline buttons

6. **Notes Section**
   - Free-form text area
   - Auto-save

7. **Actions Footer**
   - "Delete Application" - Danger button
   - "View Original Job" - Link

---

## PAGE 5: Analytics Dashboard View

### Purpose
Visualize job search performance, market insights, and application success metrics.

### Layout Structure
```
+-----------------------------------------------------------------+
| Header: "Analytics"    [Date Range: Last 30 days] [Export]       |
+-----------------------------------------------------------------+
| Stat Cards Row (4 cards)                                         |
+-----------------------------------------------------------------+
| +-----------------------------+ +-----------------------------+ |
| |                             | |                             | |
| |   Application Funnel        | |   Jobs by Source            | |
| |   (Horizontal bar chart)    | |   (Horizontal bar chart)    | |
| |                             | |                             | |
| +-----------------------------+ +-----------------------------+ |
+-----------------------------------------------------------------+
| +-----------------------------+ +-----------------------------+ |
| |                             | |                             | |
| |   Activity Timeline         | |   Salary Distribution       | |
| |   (Line/Area chart)         | |   (Histogram)               | |
| |                             | |                             | |
| +-----------------------------+ +-----------------------------+ |
+-----------------------------------------------------------------+
| +------------------+ +------------------+ +------------------+  |
| | Top Companies    | | Top Skills       | | Response Times   |  |
| | (List)           | | (Tag cloud)      | | (Stats)          |  |
| +------------------+ +------------------+ +------------------+  |
+-----------------------------------------------------------------+
```

### Stat Cards Row

**Layout:** 4 equal cards, horizontal, gap 16px

**Card Design:**
- Background: Card
- Border-radius: 12px
- Padding: 20px
- Shadow: SM
- Hover: Shadow MD, transition

**Card Content:**
- **Icon:** 24px in 40px circle (background: icon color at 10%)
- **Label:** 12px, muted, uppercase
- **Value:** 32px, bold
- **Trend:** Arrow icon + percentage + "vs last period"
  - Green up arrow for positive
  - Red down arrow for negative

**4 Stat Cards:**

1. **Total Jobs Found**
   - Icon: Search (blue)
   - Value: "1,247"
   - Trend: "+23% vs last month"

2. **Applications Sent**
   - Icon: Send (purple)
   - Value: "45"
   - Trend: "+12% vs last month"

3. **Response Rate**
   - Icon: Message (green)
   - Value: "32%"
   - Trend: "+5% vs last month"

4. **Interview Rate**
   - Icon: Calendar (amber)
   - Value: "18%"
   - Trend: "-2% vs last month"

---

### Chart Cards

**Common Card Style:**
- Background: Card
- Border-radius: 16px
- Padding: 24px
- Shadow: SM

**Card Header:**
- Title: 16px, semibold
- Subtitle: 12px, muted (optional)
- Actions: Dropdown for chart options (top-right)

#### Chart 1: Application Funnel

**Type:** Horizontal funnel/bar chart

**Data:**
- Applied: 150 (100%) - Full width, blue
- Reviewed: 45 (30%) - 30% width, purple
- Interview: 12 (27% of reviewed) - Proportional, amber
- Offer: 2 (17% of interview) - Proportional, green

**Design:**
- Bars with rounded ends
- Percentage label on each bar
- Count inside bar (if fits) or beside
- Gradient fill (darker to lighter)
- Animated on load (bars grow from left)

---

#### Chart 2: Jobs by Source

**Type:** Horizontal bar chart

**Data:** Top 10 job sources with job counts

**Design:**
- Sorted by count (highest first)
- Source logo/icon + name on Y-axis
- Bar fills proportionally to max
- Count label at end of bar
- Primary color with varying opacity
- Hover: Highlight bar, show tooltip

---

#### Chart 3: Activity Timeline

**Type:** Area chart or line chart

**Data:** Daily job search activity over selected period

**Metrics (toggleable):**
- Jobs Found (blue line)
- Applications Sent (purple line)
- Responses (green line)

**Design:**
- X-axis: Dates
- Y-axis: Count
- Gradient fill under lines
- Dots on data points
- Hover: Vertical line with tooltip showing all values

---

#### Chart 4: Salary Distribution

**Type:** Histogram

**Data:** Salary ranges of found jobs

**Bins:**
- $0-30K
- $30K-60K
- $60K-90K
- $90K-120K
- $120K-150K
- $150K-200K
- $200K+

**Design:**
- Vertical bars with rounded tops
- Count label above each bar
- X-axis: Salary ranges
- Y-axis: Number of jobs
- Primary color with gradient

---

### Bottom Row (3 smaller widgets)

#### Widget 1: Top Companies

**Card:** 1/3 width

**Content:**
- Numbered list (1-10)
- Company logo (24px) + name + job count
- Scrollable if more than fits

**Design:**
- Rank number: Bold, primary color
- Company name: 14px, medium
- Count: Right-aligned, muted badge

---

#### Widget 2: Top Skills in Demand

**Type:** Tag cloud or horizontal bar

**Content:**
- Most requested skills from job listings
- Size/color indicates frequency

**Design (Tag Cloud):**
- Varying font sizes (12px - 24px)
- Color intensity based on count
- Click: Filters jobs by skill

---

#### Widget 3: Response Time Stats

**Content:**
- Average days to first response
- Average days to interview
- Fastest response
- Comparison to industry average

**Design:**
- Stat rows with label + value
- Progress bars comparing to average
- Color coding (green if faster than average)

---

## PAGE 6: CV Optimizer View

### Purpose
AI-powered CV optimization for specific job applications.

### Main View (Teaser Card)

**Full-width Card:**
- Background: Gradient (primary to purple)
- Border-radius: 16px
- Padding: 40px
- Text: White

**Content:**
- **Icon:** Large AI/document icon (64px)
- **Title:** "AI-Powered CV Optimizer" - 28px, bold
- **Description:** "Tailor your CV for specific jobs to increase your chances of getting noticed. Our AI analyzes job requirements and optimizes your CV for ATS systems."
- **Features List:**
  - Match score analysis
  - Keyword optimization
  - ATS-friendly formatting
  - Cover letter generation
- **CTA Button:** "Open CV Optimizer" - Large white button

---

## DIALOG 1: CV Optimizer Dialog

### Purpose
Full CV optimization workflow in a modal dialog.

### Dialog Specifications

**Size:** 900px wide x 700px tall
**Background:** Overlay with blur
**Dialog:** Card style, rounded 16px, shadow XL

### Layout Structure
```
+-----------------------------------------------------------------+
| Header: "CV Optimizer"                              [X Close]    |
+-----------------------------------------------------------------+
| +---------------------------------------------------------+     |
| | Step Indicator: (1) Select Job  (2) Review CV  (3) Optimize   |
| +---------------------------------------------------------+     |
+-----------------------------------------------------------------+
|                                                                  |
|   STEP CONTENT AREA                                              |
|                                                                  |
|                                                                  |
|                                                                  |
+-----------------------------------------------------------------+
| Footer: [Cancel]                       [Back] [Next / Optimize]  |
+-----------------------------------------------------------------+
```

### Step 1: Select Job

**Job Selection:**
- Dropdown: "Select a job to optimize for"
- Recent jobs list (last 10 viewed/bookmarked)
- Search input to find other jobs
- Or: Paste job description manually (text area)

**Selected Job Preview:**
- Mini job card showing: Title, Company, Key requirements (3-5 tags)

**CV Format Selection:**
- Radio cards for format:
  - US Format (standard)
  - EU Format (Europass)
  - UK Format (with references)
  - Freelance Format (portfolio-focused)

---

### Step 2: Review Current CV

**Split View:**

**Left: Current CV**
- Text area showing current CV content
- Editable (can make pre-changes)
- "Upload Different CV" button

**Right: Job Requirements**
- Extracted requirements from job
- Skills checklist (have/missing indicators)
- Experience requirements
- Education requirements

---

### Step 3: Optimization Results

**Tab Interface:**

**Tab 1: Optimized CV**
- Full optimized CV text
- Changes highlighted (additions in green, reorganized in yellow)
- "Copy to Clipboard" button
- "Download as .docx" button
- "Download as .pdf" button

**Tab 2: Cover Letter**
- AI-generated cover letter
- Editable text area
- "Copy" and "Download" buttons

**Tab 3: Analysis**
- **Match Score Gauge:** Large circular gauge (150px)
- **Improvements Made:** Checklist of changes
- **Skills Analysis:**
  - Matching skills (green tags)
  - Added keywords (blue tags)
  - Skills gap (red tags with suggestions)
- **ATS Score:** Percentage with tips
- **Suggestions:** List of further improvements

---

### Loading State (During Optimization)

**Overlay on dialog content:**
- Semi-transparent background
- Centered loading spinner (64px)
- Status message: "Analyzing job requirements..."
- Progress: "Step 2 of 4: Optimizing content..."
- Animated progress bar

---

## DIALOG 2: Settings Dialog

### Purpose
Application configuration across multiple categories.

### Dialog Specifications

**Size:** 800px wide x 600px tall
**Layout:** Tab-based navigation

### Tab Navigation (Left sidebar)

**Tabs:**
1. API Keys
2. Scraping
3. Notifications
4. Appearance
5. Data & Storage

**Tab Style:**
- Vertical list
- Icons + Labels
- Selected: Primary background, bold text
- Hover: Light primary background

---

### Tab 1: API Keys

**OpenAI API Key:**
- Label: "OpenAI API Key"
- Input: Password type with show/hide toggle
- Help text: "Required for CV optimization features"
- Validation button: "Validate" - Shows checkmark or X
- Link: "Get API key from OpenAI"

**Other API Keys (if applicable):**
- Same pattern for any other services

---

### Tab 2: Scraping Settings

**Enabled Scrapers:**
- Checklist of all 30+ scrapers
- Grouped by category (collapsible)
- "Enable All" / "Disable All" buttons

**Rate Limiting:**
- Slider: Requests per second (1-5)
- Help text: "Lower values are safer but slower"

**Results Settings:**
- Max results per source: Number input (10-100)
- Request timeout: Slider (5-60 seconds)
- Retry attempts: Number input (1-5)

---

### Tab 3: Notifications

**Email Notifications:**
- Toggle: Enable email notifications
- Input: Email address
- Checkboxes:
  - [ ] New matching jobs found
  - [ ] Application status changes
  - [ ] Interview reminders
  - [ ] Daily digest

**Desktop Notifications:**
- Toggle: Enable desktop notifications
- Same checkboxes as email

---

### Tab 4: Appearance

**Theme:**
- Segmented control: [Light] [Dark] [System]
- Live preview thumbnail

**Font Size:**
- Slider: Small / Medium / Large / Extra Large

**Display Options:**
- [ ] Compact mode (denser layout)
- [ ] Show salary in job cards
- [ ] Show match score in job cards
- [ ] Animate transitions

---

### Tab 5: Data & Storage

**Database Location:**
- Current path display
- "Change Location" button (file picker)

**Backup:**
- Toggle: Auto-backup enabled
- Backup interval dropdown (Daily, Weekly, Monthly)
- "Backup Now" button
- Last backup: timestamp

**Cleanup:**
- "Delete jobs older than" dropdown (30 days, 60 days, 90 days, Never)
- "Clear All Data" danger button with confirmation

**Export:**
- "Export All Data" button (JSON format)

---

### Dialog Footer

**Buttons:**
- "Cancel" - Secondary, closes without saving
- "Apply" - Primary, saves and keeps open
- "Save" - Primary, saves and closes

---

## DIALOG 3: Profile Wizard

### Purpose
Multi-step onboarding wizard for new users.

### Dialog Specifications

**Size:** 700px wide x 600px tall
**Style:** Wizard with step indicator

### Step Indicator (Top)

**Design:**
- Horizontal stepper
- 6 circles connected by lines
- Completed: Filled primary with checkmark
- Current: Filled primary, larger
- Upcoming: Outline grey
- Labels below each step

**Steps:**
1. Personal
2. Professional
3. Skills
4. Preferences
5. CV Upload
6. Review

---

### Step 1: Personal Information

**Fields:**
- Full Name* (required) - Text input
- Email* (required) - Email input with validation
- Phone Number - Tel input with country code
- LinkedIn URL - URL input with validation
- Portfolio/Website URL - URL input

**Layout:** 2-column form where applicable

---

### Step 2: Professional Background

**Fields:**
- Current Job Title - Text input
- Years of Experience - Number spinner (0-50)
- Education Level - Dropdown (High School, Bachelor's, Master's, PhD, Other)
- Industries of Interest - Multi-select checkboxes
- Career Summary - Text area (500 char limit)

---

### Step 3: Skills & Certifications

**Skills Section:**
- Tag input: Type skill, press Enter to add
- Suggestions dropdown while typing
- Remove skill with X button
- "Add from common skills" expandable section

**Certifications Section:**
- Same tag input pattern
- Fields for: Name, Issuer, Year obtained

**Languages Section:**
- Add language with proficiency level (Basic, Conversational, Fluent, Native)

---

### Step 4: Job Preferences

**Job Types:**
- Checkboxes: IT/Programming, Civil Engineering, Freelance, Marketing, Other

**Employment Type:**
- Checkboxes: Full-time, Part-time, Contract, Freelance, Internship

**Remote Preference:**
- Radio: Fully Remote, Hybrid, On-site, No Preference

**Locations:**
- Tag input for preferred locations
- "Remote only" checkbox

**Salary Expectations:**
- Currency dropdown
- Min/Max range inputs
- Period: per year / per hour

---

### Step 5: CV Upload

**Upload Area:**
- Large drop zone with dashed border
- Icon: Upload cloud
- Text: "Drag & drop your CV here or click to browse"
- Supported formats: PDF, DOCX, TXT

**After Upload:**
- File name with size
- "Preview" button
- "Remove" button
- Text extraction preview

**Or Manual Entry:**
- "Enter CV text manually" link
- Opens text area

---

### Step 6: Review & Complete

**Summary Cards:**
- Personal Info summary (editable via "Edit" link)
- Professional summary
- Skills & Certifications count
- Preferences summary
- CV status

**Action:**
- "Complete Setup" primary button
- Takes to dashboard after completion

---

### Wizard Footer

**Navigation:**
- "Back" button (hidden on step 1)
- "Next" button (becomes "Complete" on last step)
- "Skip for now" link (where applicable)
- Progress indicator: "Step 2 of 6"

---

## DIALOG 4: Export Dialog

### Purpose
Export application data in various formats.

### Dialog Specifications

**Size:** 600px wide x 500px tall

### Content

**Data Selection:**
- Checkboxes:
  - [ ] Jobs (found jobs data)
  - [ ] Applications (with status history)
  - [ ] Analytics data
  - [ ] Profile information

**Format Selection:**
- Radio cards:
  - JSON (full data structure)
  - CSV (spreadsheet compatible)
  - Excel (multi-sheet workbook)
  - PDF (formatted report)

**Date Range:**
- From date picker
- To date picker
- Quick buttons: "Last 7 days", "Last 30 days", "All time"

**Options:**
- [ ] Include archived items
- [ ] Include notes and comments
- [ ] Anonymize personal data

**Preview:**
- Small preview of what will be exported
- Row count per data type

---

### Footer

- "Cancel" - Secondary
- "Export" - Primary, shows file save dialog

**Export Progress:**
- Progress bar during export
- Status message
- "Open File" / "Open Folder" after completion

---

## Micro-interactions & Animations

### Loading States

**Spinner:**
- Circular, primary gradient
- 60 FPS smooth rotation
- Sizes: Small (16px), Medium (24px), Large (48px)

**Skeleton Loading:**
- Grey shimmer animation
- Matches shape of content loading
- Pulse animation (opacity 0.5 to 1)

**Progress Bar:**
- Determinate: Fills left to right with percentage
- Indeterminate: Infinite sliding gradient

---

### Button Interactions

**Primary Button:**
- Hover: Background darkens, subtle lift (translateY -1px)
- Active: Background darker, press down (translateY 1px)
- Loading: Spinner replaces text, disabled state

**Secondary Button:**
- Hover: Background fills, border darkens
- Active: Invert colors momentarily

**Icon Button:**
- Hover: Background circle appears
- Active: Scale down 0.95

---

### Card Interactions

**Hover:**
- Shadow increases (SM to MD)
- Slight lift (translateY -2px)
- Border may highlight

**Selection:**
- Border becomes primary
- Background tints with primary
- Checkmark or indicator appears

**Drag:**
- Shadow increases dramatically
- Slight rotation (1-2deg)
- Opacity reduces to 0.9
- Cursor: grabbing

---

### Transitions

**Page/View Transitions:**
- Fade + slide (300ms ease)
- New view slides in from right
- Old view fades and slides left

**Modal Dialogs:**
- Background: Fade in (200ms)
- Dialog: Scale from 0.95 to 1 + fade (300ms ease-out)

**Collapsible Sections:**
- Height animation (300ms ease)
- Chevron rotation (200ms)

**Notifications/Toasts:**
- Slide in from top-right
- Auto-dismiss with progress bar
- Slide out on dismiss

---

### Status Indicators

**Dot Pulse (Active/Loading):**
- Opacity pulse 0.5 to 1
- Scale pulse 1 to 1.2
- Repeating, 1.5s duration

**Success Animation:**
- Checkmark draws in (SVG path animation)
- Circle grows from center
- Green color

**Error Shake:**
- Horizontal shake (3 oscillations)
- Red border flash

---

## Accessibility Guidelines

### Color Contrast
- All text meets WCAG AA (4.5:1 for normal, 3:1 for large)
- Interactive elements clearly distinguishable
- Don't rely on color alone for information

### Focus States
- Visible focus ring (2px primary color with offset)
- Tab order logical and complete
- Skip links for keyboard navigation

### Screen Reader Support
- All images have alt text
- Form labels properly associated
- ARIA labels on icon-only buttons
- Live regions for dynamic content

### Touch Targets
- Minimum 44x44px for touch targets
- Adequate spacing between interactive elements

---

## Responsive Considerations

### Sidebar Behavior
- Below 1200px: Sidebar collapses to icons only
- Below 900px: Sidebar becomes off-canvas drawer
- Hamburger menu button appears

### Main Content
- Fluid width with max-width
- Grid columns reduce on smaller screens
- Cards stack vertically on mobile

### Tables
- Horizontal scroll on small screens
- Or transform to card layout

### Dialogs
- Max 90% viewport width on small screens
- Full-screen on mobile

---

## Empty States & Error States

### Empty State Design

**Container:**
- Centered content
- Illustration (optional) or large icon
- Primary message (16px, semibold)
- Secondary message (14px, muted)
- CTA button if applicable

**Examples:**
- No jobs found: "No jobs match your search. Try adjusting your filters."
- No applications: "You haven't applied to any jobs yet. Start exploring!"
- No analytics: "Not enough data yet. Keep searching and applying!"

### Error State Design

**Toast Notification (for recoverable errors):**
- Red background/border
- Error icon
- Brief message
- Dismiss button
- Action button if recoverable

**Inline Error (for form validation):**
- Red border on input
- Error message below input
- Error icon inside input

**Full Page Error (for critical failures):**
- Centered error illustration
- "Something went wrong" heading
- Technical details (expandable)
- "Try Again" and "Contact Support" buttons

---

## Component Library Summary

### Buttons
- Primary (gradient background, white text)
- Secondary (outline, primary text)
- Tertiary (text only, no background)
- Danger (red variant)
- Icon Button (circular, icon only)
- FAB (Floating Action Button)

### Inputs
- Text Input (with optional left/right icons)
- Password Input (with show/hide toggle)
- Textarea (auto-resize option)
- Select Dropdown
- Multi-select
- Date Picker
- Range Slider (single and dual handle)
- Toggle Switch
- Checkbox
- Radio Button
- Tag Input

### Data Display
- Card (basic, clickable, selectable)
- Badge (status colors)
- Tag/Chip (removable)
- Avatar (image, initials, placeholder)
- Progress Bar (determinate, indeterminate)
- Circular Progress/Gauge
- Stat Card
- Timeline
- Table (sortable, selectable rows)

### Feedback
- Toast/Notification
- Modal Dialog
- Confirmation Dialog
- Tooltip
- Popover
- Loading Spinner
- Skeleton Loader
- Empty State
- Error State

### Navigation
- Sidebar (collapsible)
- Nav Button (with icon, badge)
- Tab Bar (horizontal, vertical)
- Breadcrumb
- Stepper/Wizard Progress
- Segmented Control

### Layout
- Container (max-width, centered)
- Grid (responsive columns)
- Flex Row/Column
- Divider
- Spacer
- Collapsible Section/Accordion
- Split Panel (resizable)

---

## File Assets Needed

### Icons (Recommend using Lucide, Heroicons, or Phosphor)
- Search, Filter, Sort
- Home, Dashboard
- Briefcase, Building (company)
- MapPin, Globe (location)
- Calendar, Clock
- DollarSign, CreditCard (salary)
- User, Users
- FileText, FilePlus (CV/documents)
- Bookmark, Heart, Star
- Send, Mail, MessageCircle
- Check, X, AlertCircle, Info
- ChevronDown, ChevronRight, ChevronLeft
- Plus, Minus, Edit, Trash
- Download, Upload, ExternalLink
- Settings, Sliders
- Bell, BellOff
- Eye, EyeOff
- Copy, Clipboard
- BarChart, PieChart, TrendingUp
- Kanban, List, Grid

### Illustrations (for empty states, onboarding)
- Job search illustration
- Empty inbox/no results
- Success/celebration
- Error/warning
- Onboarding welcome

### Logos
- Application logo (with icon variant)
- Job platform logos (LinkedIn, Indeed, Glassdoor, etc.) - for source indicators

---

## Design Deliverables Checklist

- [ ] Design System (colors, typography, spacing, shadows)
- [ ] Component Library (all reusable components)
- [ ] Page: Dashboard
- [ ] Page: Job Search (with all states)
- [ ] Page: Applications Tracker (Kanban + List views)
- [ ] Page: Analytics Dashboard
- [ ] Page: CV Optimizer landing
- [ ] Dialog: CV Optimizer (3-step wizard)
- [ ] Dialog: Settings (5 tabs)
- [ ] Dialog: Profile Wizard (6 steps)
- [ ] Dialog: Export
- [ ] Sidebar component
- [ ] Empty states for all views
- [ ] Error states
- [ ] Loading states
- [ ] Dark theme variants
- [ ] Responsive breakpoints
- [ ] Micro-interactions specifications
- [ ] Icon set
- [ ] Illustration set

---

This comprehensive prompt covers every screen, component, interaction, and design specification for the JobHunting application. Use this as your complete reference when designing in Stretch.
