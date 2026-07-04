# Design Philosophy

The UI should feel like Linear, Vercel, Warp and Grafana had a child.

Avoid looking like a student dashboard.

The interface should be clean, spacious and highly information dense without becoming cluttered.

---

# Color Palette

Primary Background

#FAFAF7

Secondary Background

#F3F7F4

Cards

#FFFFFF

Borders

#E6ECE8

Primary Text

#1C1F1D

Secondary Text

#68736D

Accent

#63C5A5

Success

#48B07A

Warning

#E8B44D

Danger

#D96A5E

Hover

#EEF7F3

Selection

#DDF3EA

No purple.

No neon colors.

No saturated blues.

Use mint green as the primary accent throughout the application.

---

# Typography

Inter

Weights

400

500

600

700

Large spacing.

Readable hierarchy.

Rounded corners.

No excessive gradients.

No glassmorphism.

---

# Overall Feel

Modern enterprise software.

Not startup landing page.

Not gaming UI.

Think:

- Grafana
- Linear
- Vercel Dashboard
- Redis Cloud
- PlanetScale

---

# Layout

Left Sidebar

- Cluster
- Brokers
- Topics
- Partitions
- Producers
- Consumers
- Replication
- Consumer Groups
- Metrics
- Logs
- Settings

Top Navigation

Cluster selector

Search

Notifications

Profile

Main Area

Responsive cards

Tables

Charts

Topology visualizations

---

# Dashboard

Cards

- Active Brokers
- Topics
- Partitions
- Messages/sec
- Throughput
- Replication Lag
- Consumer Lag
- Storage Used

Charts

- Publish Rate
- Consume Rate
- Replication Traffic
- Storage Growth
- Leader Elections

---

# Topics Page

Table

Topic

Partitions

Replication Factor

Retention

Message Count

Storage

Search

Pagination

Filters

Create Topic Modal

Delete Topic Modal

---

# Topic Detail

Partition List

Leader

Followers

ISR

Offsets

Latest Messages

Producer Activity

Consumer Groups

---

# Broker Detail

CPU

Memory

Disk

Network

Heartbeat

Current Leaders

Replica Assignments

Health Status

---

# Consumer Groups

Lag Chart

Offset Commit Timeline

Partition Ownership

Members

Rebalancing Events

---

# Message Explorer

Read messages from any partition.

Pagination by offset.

Search payload.

Filter by timestamp.

Pretty-print JSON.

Hex viewer for binary payloads.

---

# Cluster Topology

Interactive node graph.

Leaders highlighted.

Followers shown.

Replication paths animated subtly.

Broker failures shown in red.

---

# Animations

Very subtle.

150–250ms.

Fade

Slide

Scale

Nothing bouncy.

---

# Tables

Compact.

Sticky headers.

Alternating row hover.

Rounded containers.

No zebra striping.

---

# Empty States

Illustrations should be simple line icons.

Clear call-to-action.

Minimal text.

---

# Mobile

Tablet supported.

Desktop-first.

No need for full phone optimization.

---

# Theme

Light only.

Dark mode can be a stretch goal.

The interface should communicate reliability, observability and infrastructure, not consumer software.