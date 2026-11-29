# Name: Group Project: Forest Fire
# Dimensions: 2

# --- Set up executable path, do not edit ---
import sys
import inspect
import numpy as np
this_file_loc = (inspect.stack()[0][1])
main_dir_loc = this_file_loc[:this_file_loc.index('ca_descriptions')]
sys.path.append(main_dir_loc)
sys.path.append(main_dir_loc + 'capyle')
sys.path.append(main_dir_loc + 'capyle/ca')
sys.path.append(main_dir_loc + 'capyle/guicomponents')
# ---

from capyle.ca import Grid2D, Neighbourhood, CAConfig, randomise2d
import capyle.utils as utils

#VARIABLES TO CHANGE e.g. SETTINGS
#These variables can be changed to change the GUI e.g. where the fire starst from
#This decides where the fire starts form either the Power plant(P) or Incinerator(I)
FIRE_STARTING = "P" #Use P for power plant I for incinerator must be capital

#This is which direction wind comes from we opted to use compass rather than degree varible
#N win comes from the north and goes south
#OPTIONS: N,NE,E,SE,S,SW,W,NW
WIND_DIRECTION ="N" 
# This is used for wind speed in m/s (0= no wind)
WIND_SPEED = 8

#This is for Q3 of the brief: the water drop
#MAX WATER DROP IS 12.5 km^2 so area must be max this size
#use like coorinates e.g. [(0,5,0,2.5)]
WATER_DROP = []

#This is for Q4 of the brief: extension of the forest
#use like water drop e.g. [(0,5,0,2.5)]
DENSE_FOREST_EXT = []

#The map is 50km x 50 km but the map we make is 100x 100 cells so each cell is around 0.5kmx0.5km
GRID_SIZE = 100
MAP_SIZE_KM = 50
CELL_SIZE = MAP_SIZE_KM/GRID_SIZE
CELL_AREA_KM2 = CELL_SIZE ** 2
MAX_WATER_KM2 = 12.5

CHAPARRAL = 0
LAKE = 1 
DENSE_FOREST = 2
SCRUBLAND = 3
BURNING_C = 4 # burning chaparral
BURNING_DF = 5 # burning dense forest
BURNING_S = 6 # burning scubland
BURNT_DOWN = 7
TOWN = 8
WET = 9 #land effected by water drop
ALL_STATES = (CHAPARRAL, LAKE, DENSE_FOREST, SCRUBLAND, BURNING_C, BURNING_DF, BURNING_S, BURNT_DOWN, TOWN, WET)


#Burnoing probabilities
#These are the percentage chance a neighbour cell gets teh adjacent cells to catch alight
#The values are gained from our joint research which we made litreture reviews from
BURNING_PROBABILITIES = {
    SCRUBLAND: 0.2484,
    CHAPARRAL: 0.0672,
    DENSE_FOREST: 0.0213,
}

#how long one generation lasts
MIN_PER_GEN = 6

#how long each fuel can burn for
BURN_LENGTH = {
    BURNING_S: 6,
    BURNING_C: 3 * 24,
    BURNING_DF: 30 * 24,
}

#Wind factor tuned to our research in the litreture review
WIND_C1 = 0.201
WIND_C2 = 1.118

#The angle the fire travels in when
SPREAD_BEARINGS = np.array([135, 180, 225, 90, 270, 45, 0, 315])

#Diagonal neighbours are further away so need a lower chance to spread
DISTANCE_FACTOR = np.array([1 / np.sqrt(2) if (bearing % 90) else 1 for bearing in SPREAD_BEARINGS])

#where the town is
TOWN_KM = (18.75, 21.25, 3.75, 6.25)

# Compass bearing (degrees clockwise from north) of each wind direction
COMPASS_BEARINGS = {"N": 0, "NE": 45, "E": 90, "SE": 135, "S": 180, "SW": 225, "W": 270, "NW": 315}


def burn_generations():
    """Converts BURN_LENGTH into a number of generations for each burning state"""
    return {state: round(hours * 60 / MIN_PER_GEN) for state, hours in BURN_LENGTH.items()}

BURN_GENERATIONS = burn_generations()

def wind_factors(wind_from, wind_speed):
    """Returns the wind factor p_w for each of the 8 neighbours (NW, N, NE, W, E, SW, S, SE)."""
    if wind_from not in COMPASS_BEARINGS:
        raise ValueError(f"Wind direction must be one of {list(COMPASS_BEARINGS)}, not '{wind_from}'")
    # the wind blows TOWARDS the opposite direction to where it comes from so we need to flip it
    wind_to_deg = COMPASS_BEARINGS[wind_from] + 180
    theta = np.radians(SPREAD_BEARINGS - wind_to_deg)
    return np.exp(WIND_C1 * wind_speed) * np.exp(WIND_C2 * wind_speed * (np.cos(theta) - 1))

class FireState:
    """Everything we need to remember between generations, Used in transition_function by CAPyLE"""

    def __init__(self, grid_dims, wind_from=None, wind_speed=None, burning_probability=None):
        if wind_from is None:
            wind_from = WIND_DIRECTION
        if wind_speed is None:
            wind_speed = WIND_SPEED
        self.burning_probability = burning_probability or BURNING_PROBABILITIES
        self.direction_factor = wind_factors(wind_from, wind_speed) * DISTANCE_FACTOR
        self.burn_limit = burn_generations()
        # how many generations each cell has been burning for
        self.burning_duration = np.zeros(grid_dims, dtype=int)
        self.generation = 0
        self.town_reached_at = None


def setup(args):
    """Set up the config object used to interact with the GUI"""
    config_path = args[0]
    config = utils.load(config_path)
    # -- THE CA MUST BE RELOADED IN THE GUI IF ANY OF THE BELOW ARE CHANGED --
    config.title = "Group Project: Forest Fire"
    config.dimensions = 2 
    Chaparral = 0
    Lake = 1 
    Dense_Forest = 2
    Scrubland = 3
    Burning_c = 4 # burning chaparral
    Burning_df = 5 # burning dense forest
    Burning_s = 6 # burning scubland
    Burnt_down = 7
    Town = 8
    Wet = 9 #land effected by water drop
    config.states = (Chaparral, Lake, Dense_Forest, Scrubland, Burning_c, Burning_df, Burning_s, Burnt_down, Town, Wet)
    # -------------------------------------------------------------------------

    # ---- Override the defaults below (these may be changed at anytime) ----

    config.state_colors = [(0.58,0.58,0),(0,0,1),(0,0.24,0),(1,1,0),(0.55,0.18,0),(0.63,0,0),(0.92,0.4,0),(0,0,0),(1, 0, 1),(0.6, 0.85, 1),]
    # Grid has to be 400 by 400 due to the location of the town
    config.grid_dims = (GRID_SIZE,GRID_SIZE)
    config.num_generations = 1500
    config.wrap = False
    config.initial_grid = create_initial_grid(config)
    

    # ----------------------------------------------------------------------

    # the GUI calls this to pass the user defined config
    # into the main system with an extra argument
    # do not change
    if len(args) == 2:
        config.save()
        sys.exit()
    return config


def create_initial_grid(config, fire_starting = None, water_drop = None, extra_forest = None):
    # Creates the initial layout of the grid using the schematic of the region
    fire_starting = FIRE_STARTING if fire_starting is None else fire_starting
    water_drop = WATER_DROP if water_drop is None else water_drop
    extra_forest = DENSE_FOREST_EXT if extra_forest is None else extra_forest


    # Initially sets every tile to Chaparral
    grid = np.full(config.grid_dims, 0, dtype=int)
    
    # Lake retangles
    add_rectangle(config, grid, 17.5, 22.5, 27.5, 37.5, 1)
    add_rectangle(config, grid, 37.5, 40, 10, 22.5, 1)

    # Dense forest rectangles:
    add_rectangle(config, grid, 0, 25, 42.5, 45, 2)
    add_rectangle(config, grid, 5, 12.5, 20, 42.5, 2)
    add_rectangle(config, grid, 5, 25, 15, 20, 2)
    add_rectangle(config, grid, 32.5, 45, 35, 40, 2)

    # Q4 extra dense forest
    for rectangle in extra_forest:
        add_rectangle(config, grid, *rectangle, 2)

    # Shrubland rectangle
    add_rectangle(config, grid, 25, 45, 25, 27.5, 3)
    
    # Town rectangle
    add_rectangle(config, grid, *TOWN_KM, 8)

    #Q3 water drop mechanic
    for rectangle in water_drop:
        add_rectangle(config, grid, *rectangle,9)
    water_km2 =np.sum(grid == 9)*CELL_AREA_KM2
    if water_km2> MAX_WATER_KM2:
        raise ValueError(f"Water drop covers {water_km2} km^2, the most allowed is {MAX_WATER_KM2} km^2")

    
    #starts from power plant if nothing is given
    if fire_starting.upper() == "P":
        add_rectangle(config, grid, 0, 1, 49, 50, 4)
    elif fire_starting.upper() =="I":
        add_rectangle(config, grid, 49, 50, 49, 50, 4)
    else:
        add_rectangle(config, grid, 0, 1, 49, 50, 4)

    return grid

def add_rectangle(config, grid, start_x_km, end_x_km, start_y_km, end_y_km, state):
        # Add rectangles to the grid using the km measurements given in the schematic of the region

        length_x, length_y = config.grid_dims
        
        # Converts the x km measurements into points on the grid
        start_x = int((start_x_km / 50) * length_y)
        end_x = int((end_x_km / 50) * length_y)

        # Converts the y km measurements into points on the grid.
        # NumPy starts at the top, so invert the y-axis.
        start_y = int(((50 - end_y_km) / 50) * length_x)
        end_y = int(((50 - start_y_km) / 50) * length_x)

        grid[start_y:end_y, start_x:end_x] = state

def transition_function(grid, neighbourstates, neighbourcounts, burning_duration,fire):
    """Function to apply the transition rules
    and return the new grid"""
    # unpack state counts for all unique states
    Chaparral_neighbours, Lake_neighbours, Dense_Forest_neighbours, Scrubland_neighbours, Burning_c_neighbours, Burning_df_neighbours, Burning_s_neighbours, Burnt_down_neighbours, Town_neighbours, Wet_neighbours = neighbourcounts
    burning_neighbours = Burning_c_neighbours + Burning_df_neighbours + Burning_s_neighbours
    # identifies what the tile is 
    is_chaparral = (grid == 0)
    is_dense_forest = (grid == 2)
    is_scrubland = (grid == 3)
    is_burning = (grid == 4) | (grid == 5) | (grid == 6)
    is_burning_chaparral = (grid == 4)
    is_burning_dense_forest = (grid == 5)
    is_burning_scrubland = (grid == 6)

    if fire.town_reached_at is None and np.any((grid == 8) & (burning_neighbours > 0)):
        fire.town_reached_at = fire.generation

    
    # Adds 1 to the duration if the cell is currently burning and checks if the cell should stop burning
    burning_duration[is_burning] += 1
    burnt_out = stops_burning(is_burning_chaparral, is_burning_dense_forest, is_burning_scrubland, burning_duration)
    

    
    neighbour_burning = burning(np.asarray(neighbourstates))
    burn_chance = np.zeros(grid.shape)
    for fuel, p in fire.burning_probability.items():
        burn_chance[grid == fuel] = p

    factors = fire.direction_factor[:, np.newaxis, np.newaxis]
    chance_from_direction = np.minimum(burn_chance * factors, 1)

    chance_not_lit = np.prod(np.where(neighbour_burning, 1 - chance_from_direction, 1), axis=0)
    catches_fire = np.random.random(grid.shape) < 1 - chance_not_lit

    starts_c_burning = is_chaparral & catches_fire
    starts_df_burning = is_dense_forest & catches_fire
    starts_s_burning = is_scrubland & catches_fire
    # initial fire spreading code wasn't working so still needs to be done
    
    # starts_c_burning = ((is_chaparral) & (Burning_c_neighbours > 0)) 
    # starts_df_burning = is_dense_forest and some function that used the number of neigbours burning to determine the likelyhood the tile goes on fire
    # starts_s_burning = is_scrubland and some function that used the number of neigbours burning to determine the likelyhood the tile goes on fire
    # grid[:, :] = 0
    grid[starts_c_burning] = 4
    grid[starts_df_burning] = 5
    grid[starts_s_burning] = 6
    grid[burnt_out] = 7
    # resets the burning duration if the cell is going to burn out
    burning_duration[burnt_out] = 0
    fire.generation += 1
    return grid

def burning(states):
    return (states >= BURNING_C) & (states <= BURNING_S)

def stops_burning(is_chaparral,is_dense_forest,is_scrubland, burning_duration):
    # Determines for each burning cell if they should burn out
    # numbers can be changed to accurately represent the data in the research
    burnt_out = (
        (is_chaparral & (burning_duration > BURN_GENERATIONS[BURNING_C])) |
        (is_dense_forest & (burning_duration > BURN_GENERATIONS[BURNING_DF])) |
        (is_scrubland & (burning_duration > BURN_GENERATIONS[BURNING_S]))
    )
    return burnt_out

def step_without_gui(grid, fire):
    """Runs one generation without CAPyLE, for run_experiments.py and calibrate.py.
    Builds the neighbour grids and counts the same way CAPyLE does (NW, N, NE, W, E, SW, S, SE),
    with the edge of the map treated as lake like config.wrap above."""
    padded = np.pad(grid, 1, constant_values=LAKE)
    neighbourstates = np.array([
        padded[:-2, :-2], padded[:-2, 1:-1], padded[:-2, 2:],
        padded[1:-1, :-2],                   padded[1:-1, 2:],
        padded[2:, :-2],  padded[2:, 1:-1],  padded[2:, 2:],
    ])
    neighbourcounts = [np.sum(neighbourstates == state, axis=0) for state in ALL_STATES]
    return transition_function(grid, neighbourstates, neighbourcounts, fire.burning_duration, fire)


def generations_to_hours(generations):
    return generations * MIN_PER_GEN / 60

def main():
    """ Main function that sets up, runs and saves CA"""
    # Get the config object from set up
    config = setup(sys.argv[1:])
   
    # Makes the initial grid
    config.initial_grid = create_initial_grid(config)

    # Makes a grid of the same size that stores how long each cell has been burning for
    burning_duration = np.zeros(config.grid_dims, dtype=int)

    #Holds information about the fire
    fire = FireState(config.grid_dims)
    
    # Create grid object using parameters from config + transition function
    grid = Grid2D(config, (transition_function, burning_duration, fire))

    # Run the CA, save grid state every generation to timeline
    timeline = grid.run()

    settings = f"fire started at {FIRE_STARTING}, wind from {WIND_DIRECTION} at {WIND_SPEED} m/s"
    if fire.town_reached_at is None:
        print(f"Fire did not reach the town within {config.num_generations} generations ({settings})")
    else:
        hours = generations_to_hours(fire.town_reached_at)
        print(f"Fire reached the town at generation {fire.town_reached_at} ", f"= {hours:.1f} hours ({hours / 24:.1f} days) ({settings})")

    # Save updated config to file
    config.save()
    # Save timeline to file
    utils.save(timeline, config.timeline_path)

if __name__ == "__main__":
    main()
