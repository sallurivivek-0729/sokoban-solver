"""
Sokoban Solver using SAT (Boilerplate)
--------------------------------------
Instructions:
- Implement encoding of Sokoban into CNF.
- Use PySAT to solve the CNF and extract moves.
- Ensure constraints for player movement, box pushes, and goal conditions.

Grid Encoding:
- 'P' = Player
- 'B' = Box
- 'G' = Goal
- '#' = Wall
- '.' = Empty space
"""

from pysat.formula import CNF
from pysat.solvers import Solver

# Directions for movement
DIRS = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}

class SokobanEncoder:
    def __init__(self, grid, T):
        """
        Initialize encoder with grid and time limit.

        Args:
            grid (list[list[str]]): Sokoban grid.
            T (int): Max number of steps allowed.
        """
        self.grid = grid
        self.T = T
        self.N = len(grid)
        self.M = len(grid[0])

        self.goals = []
        self.boxes = []
        self.walls = []
        self.player_start = None

        # TODO: Parse grid to fill self.goals, self.boxes, self.player_start
        self._parse_grid()

        self.num_boxes = len(self.boxes)
        self.cnf = CNF()

    def _parse_grid(self):
        """Parse grid to find player, boxes, and goals."""
        # TODO: Implement parsing logic
        for i in range(self.N):
            for j in range(self.M):
                if(self.grid[i][j] == 'P'):
                    self.player_start = (i,j)
                if(self.grid[i][j] == 'B'):
                    self.boxes.append((i,j))
                if(self.grid[i][j] == 'G'):
                    self.goals.append((i,j))
                if(self.grid[i][j] == '#'):
                    self.walls.append((i,j))
        

    # ---------------- Variable Encoding ----------------
    def var_player(self, x, y, t):
        """
        Variable ID for player at (x, y) at time t.
        """
        # TODO: Implement encoding scheme
        return x*(self.M)*(self.T + 1) + y*(self.T + 1) + (t+1) 
    
    def var_box(self, b, x, y, t):
        """
        Variable ID for box b at (x, y) at time t.
        """
        # TODO: Implement encoding scheme
        return (b+1)*(self.M)*(self.T + 1)*(self.N) + x*(self.M)*(self.T + 1) + y*(self.T + 1) + (t+1)

    # ---------------- Encoding Logic ----------------
    def encode(self):
        """
        Build CNF constraints for Sokoban:
        - Initial state
        - Valid moves (player + box pushes)
        - Non-overlapping boxes
        - Goal condition at final timestep
        """
        # TODO: Add constraints for:
        # 1. Initial conditions
        xp,yp = self.player_start
        self.cnf.append([self.var_player(xp,yp,0)])  # Initial player position 
        for i in range(self.num_boxes):
            xb,yb = self.boxes[i]                    # Initial boxes position
            self.cnf.append([self.var_box(i,xb,yb,0)])

        # 2. Player movement
        for t in range(self.T): # Player can only move when time < T units
            for i in range(self.N):
                for j in range(self.M):
                    move_list = [-self.var_player(i,j,t),self.var_player(i,j,t+1)] # Player can remain at his position
                    for (dx,dy) in DIRS.values():
                        x1 = i + dx
                        y1 = j + dy
                        if 0<=x1<self.N and 0<=y1<self.M and (x1,y1) not in self.walls:
                            move_list.append(self.var_player(x1,y1,t+1)) # Player can move to only U,D,L,R if they are valid
                    self.cnf.append(move_list)
                    
        # 3. Box movement (push rules)
        # Backtracking style - If box is at (i,j) at 't+1', finding the possible conditions
        for t in range(self.T):
            for i in range(self.N):
                for j in range(self.M):
                    for b in range(self.num_boxes):
                        pr = [self.var_box(b,i,j,t)] # Box didn't move
                        for (dx,dy) in DIRS.values():
                            x1 = i - dx
                            y1 = j - dy
                            if 0<=x1<self.N and 0<=y1<self.M and (0<=x1-dx<self.N) and (0<=y1-dy<self.M) and (x1,y1) not in self.walls and (x1-dx,y1-dy) not in self.walls:
                                # if box is at (i,j) at 't+1' and box is in any of (i,j)'s U,D,L,R (x1,y1) at 't', then player must reach (x1,y1) at 't+1' and must be at (x1-dx,y1-dy) at 't'
                                self.cnf.append([-self.var_box(b,i,j,t+1),-self.var_box(b,x1,y1,t),self.var_player(x1,y1,t+1)]) 
                                self.cnf.append([-self.var_box(b,i,j,t+1),-self.var_box(b,x1,y1,t),self.var_player(x1-dx,y1-dy,t)])
                                # this is to check/avoid the teleportions to this box
                                pr.append(self.var_box(b,x1,y1,t))
                        
                        temp = [-self.var_box(b,i,j,t+1)] + pr
                        # this makes sure that it must have come from some of these 4 directions or stayed at it's place
                        self.cnf.append(temp)

        # 4. Non-overlap constraints
        for t in range(self.T + 1):
            for w in range(len(self.walls)): # if wall, then no player or box
                xw,yw = self.walls[w]
                self.cnf.append([-self.var_player(xw,yw,t)])
                for b in range(self.num_boxes):
                    self.cnf.append([-self.var_box(b,xw,yw,t)])
            for i in range(self.N):
                for j in range(self.M):
                    for b in range(self.num_boxes): # No 2 boxes in same place
                        for b0 in range(self.num_boxes):
                            if(b0 != b):
                                self.cnf.append([-self.var_box(b,i,j,t),-self.var_box(b0,i,j,t)])

                        self.cnf.append([-self.var_player(i,j,t),-self.var_box(b,i,j,t)]) # either player or box or none
        
        # 5. Goal conditions
        for i in range(self.num_boxes):
            self.cnf.append([self.var_box(i,g[0],g[1],self.T) for g in self.goals])  # Every box should be in some goal post

        # 6. Other conditions
        # Contains the conditions that restrict no.of players and no.of distinct boxes to be 1 each

        # for player
        for t in range(0,self.T + 1):
            p1 = []
            for i in range(0,self.N): # atleast 1 player
                for j in range(0,self.M):
                    p1.append(self.var_player(i,j,t))
            self.cnf.append(p1)

            for i in range(self.N): # only 1 player
                for j in range(self.M):
                    for i1 in range(i, self.N):
                        for j1 in range(self.M):
                            if (i1 > i) or (i1 == i and j1 > j):
                                self.cnf.append([-self.var_player(i,j,t),-self.var_player(i1,j1,t)])

            # for boxes
            for b in range(0,self.num_boxes):
                p2 = []
                for i in range(0,self.N): # atleast 1 box
                    for j in range(0,self.M):
                        p2.append(self.var_box(b,i,j,t))
                self.cnf.append(p2)

                for i in range(self.N): # only 1 box 'b'
                    for j in range(self.M):
                        for i1 in range(i, self.N):
                            for j1 in range(self.M):
                                if (i1 > i) or (i1 == i and j1 > j):
                                    self.cnf.append([-self.var_box(b,i,j,t),-self.var_box(b,i1,j1,t)])

        return self.cnf
                    
def decode(model, encoder):
    """
    Decode SAT model into list of moves ('U', 'D', 'L', 'R').

    Args:
        model (list[int]): Satisfying assignment from SAT solver.
        encoder (SokobanEncoder): Encoder object with grid info.

    Returns:
        list[str]: Sequence of moves.
    """
    N, M, T = encoder.N, encoder.M, encoder.T

    # TODO: Map player positions at each timestep to movement directions

    # player - x*(self.M)*(self.T + 1) + y*(self.T + 1) + (t+1)
    # box - (b+1)*(self.M)*(self.T + 1)*(self.N) + x*(self.M)*(self.T + 1) + y*(self.T + 1) + (t+1)


    check = {v for v in model if v > 0}
    dec_path = [None]*(T+1) # contains co-ordinates of player at each time (in order of time)
    for v in check:
        if(v < encoder.var_box(0,0,0,0)): # since box's value is set to be greater than player's for any b,x,y,t
            v = v-1
            t = v % (T+1)
            v = (v - t)//(T+1)
            y = v % M
            x = (v - y)//M
            dec_path[t] = (x,y)

    path = []
    for t in range(T): # since only T moves are possible
    #    if dec_path[t] is not None and dec_path[t + 1] is not None: # just for safe side (not needed, used for debugging)
            x1, y1 = dec_path[t]
            x2, y2 = dec_path[t + 1]
            
            for d, (dx, dy) in DIRS.items(): # parsing all directions
                if (x2 - x1, y2 - y1) == (dx, dy):
                    path.append(d)
                    break
            # If no movement found, not adding any move

    return path

def solve_sokoban(grid, T):
    """
    DO NOT MODIFY THIS FUNCTION.

    Solve Sokoban using SAT encoding.

    Args:
        grid (list[list[str]]): Sokoban grid.
        T (int): Max number of steps allowed.

    Returns:
        list[str] or "unsat": Move sequence or unsatisfiable.
    """
    encoder = SokobanEncoder(grid, T)
    cnf = encoder.encode()

    with Solver(name='g3') as solver:
        # for clause in cnf:
        #     print(clause)
        solver.append_formula(cnf)
        if not solver.solve():
            return -1

        model = solver.get_model()
        if not model:
            return -1

        return decode(model, encoder)