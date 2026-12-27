% Meridian Logistics Night Shift Assignment — instance FG-AF4D40FF24
% MiniZinc constraint model — reconciled against Sections A–G of the brief.

int: nJobs = 18;
int: nLines = 6;
set of int: JOBS = 1..nJobs;
set of int: LINES = 1..nLines;

% Priority tiers: M1=1 (highest) .. M6=6 (lowest)
array[LINES] of int: tier = [1, 2, 3, 4, 5, 6];

% Running cost[job, line]
array[JOBS, LINES] of int: cost = [|
  12, 8, 7,13, 2,12 |  % J1
   9,12,12, 3,11,11 |  % J2
   1,11,13,11,13,11 |  % J3
  12,12, 1,13,12,10 |  % J4
   1, 8, 9,10,11,10 |  % J5 — Section G waives Section F; M1 stays eligible
   9, 7, 8,10, 2, 7 |  % J6
   9,11, 8, 7, 2, 8 |  % J7
  11, 1,12, 7, 7,13 |  % J8
   1,12, 8,13, 7,12 |  % J9
   9, 2,12,10,12,11 |  % J10
  11,13, 1,13, 9, 8 |  % J11
  11,12, 8, 1,11,10 |  % J12
   1,13,13, 8,10,10 |  % J13
   1, 2,13,11, 7, 7 |  % J14
  10, 9, 7, 7,10, 1 |  % J15
  10,13, 9, 3,11,10 |  % J16
  10, 9, 1, 8, 7,11 |  % J17
  13,11,11, 9,12, 1 |  % J18
|];

% Section B clearances + Section G waiver (J5 keeps M1)
array[JOBS] of set of LINES: eligible = [
  {2,5},         % J1
  {4,6},         % J2
  {1,6},         % J3
  {1,3,5,6},     % J4
  {1,2},         % J5 — Section F barred M1 but Section G waives it
  {1,2,5},       % J6
  {2,4,5,6},     % J7
  {2,4,5,6},     % J8
  {1,2,3},       % J9
  {2,5,6},       % J10
  {2,3},         % J11
  {2,4,6},       % J12
  {1,2},         % J13
  {1,2,3},       % J14
  {1,3,5,6},     % J15
  {2,4,5,6},     % J16
  {2,3,6},       % J17
  {1,2,3,6},     % J18
];

% Decision: assign each job to exactly one line
array[JOBS] of var LINES: assign;

% Section B — eligibility
constraint forall(j in JOBS)(assign[j] in eligible[j]);

% Section A — capacity: at most 4 jobs per line
constraint forall(m in LINES)(
  sum(j in JOBS)(assign[j] = m) <= 4
);

% Section E2 — M2 must run EXACTLY 3 jobs
constraint sum(j in JOBS)(assign[j] = 2) = 3;

% Section C — separations
constraint assign[10] != assign[2];   % J10, J2
constraint assign[17] != assign[7];   % J17, J7
constraint assign[11] != assign[8];   % J11, J8
constraint assign[12] != assign[14];  % J12, J14
constraint assign[1]  != assign[17];  % J1, J17

% Section D — tier precedence (lower tier = higher priority)
constraint tier[assign[3]]  < tier[assign[15]]; % J3 > J15
constraint tier[assign[17]] < tier[assign[18]]; % J17 > J18
constraint tier[assign[3]]  < tier[assign[2]];  % J3 > J2
constraint tier[assign[9]]  < tier[assign[17]]; % J9 > J17

% Objective
var int: objective = sum(j in JOBS)(cost[j, assign[j]]);
constraint objective <= 27;

solve minimize objective;

output [
  "assignment: ", show(assign), "\n",
  "objective: ", show(objective), "\n"
];
