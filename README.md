# SprintBoard

## Overview
SprintBoard is a personal project and task management application for students and individual developers. It helps users organize projects, track task status, and monitor progress in one place.

![Use case diagram](uml/use_case.png)

### GitHub

The public GitHub repository is hosted at: https://github.com/Boorkee/prj-03-CSC3020X00

## Design

### User Stories

| ID | Story | Acceptance criteria | Points |
|---|---|---|---:|
| US#1 | As a visitor, I want to register so I can save my work. | Given a unique valid username and password, submitting registration creates an account; invalid or duplicate values are rejected. | 3 |
| US#2 | As a registered user, I want to log in and out so I can access my own projects. | Given valid credentials, login opens my dashboard; logout ends my session; invalid credentials are rejected. | 3 |
| US#3 | As a user, I want to manage projects so I can organize my work. | Given I am logged in, I can create, rename and delete my projects; other users cannot access them. | 5 |
| US#4 | As a user, I want to manage tasks so I can track individual activities. | Given I own a project, I can add, edit and delete tasks with titles and descriptions. | 5 |
| US#5 | As a user, I want to change task status so I can visualize workflow. | Given a task, changing its status moves it to Todo, In progress or Done; invalid statuses are rejected. | 5 |
| US#6 | As a user, I want to see progress so I can understand how much work remains. | Given a project, the dashboard and board show the completed task percentage, with zero for an empty project. | 3 |

### Sequence Diagram

US#5 shows how a user changes a task's status.

![Task status update sequence diagram](uml/sequence.png)

### Model

![Model class diagram](uml/class.png)

## Development Process

The project was completed over three sprints. Because this was a solo project, I played the Programmer, Tester (Role A), and Scrum/design (Role B) roles myself. Scrum meeting notes are role-play; the sprint dates and burndown reflect actual project work.

| Sprint | Planned user stories | Start | End | Completed | Observations |
|---|---|---|---|---|---|
| 1 | US#1–2 | 11/30/26 | 12/01/26 | Data model and service foundation; stories not complete end-to-end | Authentication UI carried forward |
| 2 | US#1–6 | 12/02/26 | 12/04/26 | Application code and UI for all six stories | PostgreSQL and Docker Compose configured |
| 3 | Verify US#1–6 and prepare release | 12/05/26 | 12/06/26 | All six stories verified locally | Docker Compose deployment verified |

Planning, daily Scrum, review, and retrospective notes are available in [Sprint 1](scrum/sprint_1.md), [Sprint 2](scrum/sprint_2.md), and [Sprint 3](scrum/sprint_3.md). The meeting discussions are role-played; the dates and burndown reflect the actual project timeline.

![Burndown chart](scrum/burndown.png)

## Testing

Run the test suite and generate the coverage report with:

```sh
python -m coverage run --source=src -m pytest -q
python -m coverage report
```

The white-box test checks the empty and nonempty progress-calculation branches. The black-box test exercises project and task workflows through the HTTP interface, including status changes, ownership enforcement, and CSRF rejection. A third test covers invalid inputs and duplicate registration.

The local suite passes all three tests with 97% statement coverage at this point in the history. The automated tests use SQLite.
