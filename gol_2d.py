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


# So we can select either "Power plant" or "Incinerator" for more controlled experiments.
FIRE_START_LOCATION = "Power plant"

CELL_WIDTH_KM = 0.125
TIMESTEP_MINUTES = 1

# New spread rates in km/min based on the research.
CHAPARRAL_SPREAD_RATE = 0.025
DENSE_FOREST_SPREAD_RATE = 0.005
SCRUBLAND_SPREAD_RATE = 0.065
LAKE_SPREAD_RATE = 0

# Initial ignition probability estimates derived from spread rates.
CHAPARRAL_IGNITION_PROBABILITY = CHAPARRAL_SPREAD_RATE * TIMESTEP_MINUTES / CELL_WIDTH_KM
DENSE_FOREST_IGNITION_PROBABILITY = DENSE_FOREST_SPREAD_RATE * TIMESTEP_MINUTES / CELL_WIDTH_KM
SCRUBLAND_IGNITION_PROBABILITY = SCRUBLAND_SPREAD_RATE * TIMESTEP_MINUTES / CELL_WIDTH_KM
LAKE_IGNITION_PROBABILITY = 0

# Provisional burning durations in iterations, requires further research/justification.
CHAPARRAL_BURN_DURATION = 25
DENSE_FOREST_BURN_DURATION = 50
SCRUBLAND_BURN_DURATION = 10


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
    config.states = (Chaparral, Lake, Dense_Forest, Scrubland, Burning_c, Burning_df, Burning_s, Burnt_down)
    # -------------------------------------------------------------------------

    # ---- Override the defaults below (these may be changed at anytime) ----

    config.state_colors = [(0.58,0.58,0),(0,0,1),(0,0.24,0),(1,1,0),(0.55,0.18,0),(0.63,0,0),(0.92,0.4,0),(0,0,0)]
    # Grid has to be 400 by 400 due to the location of the town
    config.grid_dims = (400,400)


    # ----------------------------------------------------------------------

    # the GUI calls this to pass the user defined config
    # into the main system with an extra argument
    # do not change
    if len(args) == 2:
        config.save()
        sys.exit()
    return config


def create_initial_grid(config, fire_start_location):
    # Creates the initial layout of the grid using the schematic of the region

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

    # Shrubland rectangle
    add_rectangle(config, grid, 25, 45, 25, 27.5, 3)

    # Town rectangle
    # will implement this when town state is added and given a colour
    # add_rectangle(config, grid, 18.75, 21.25, 3.75, 6.25, Town_State)

    # Sakhi - The town is now represented by a separate Boolean mask. This avoids introducing another state into the transition rules.

    if fire_start_location == "Power plant":
        add_rectangle(config, grid, 0, 1, 49, 50, 4)
    elif fire_start_location == "Incinerator":
        add_rectangle(config, grid, 49, 50, 49, 50, 4)
    else:
        raise ValueError("Invalid fire start location")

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


def create_town_mask(config):
    town = np.zeros(config.grid_dims, dtype=bool)

    add_rectangle(config, town, 18.75, 21.25, 3.75, 6.25, True)

    return town


def fire_reached_town(grid, town):
    # Identifies all cells currently burning, regardless of vegetation type.
    burning = (grid == 4) | (grid == 5) | (grid == 6)

    # Returns True when at least one burning cell overlaps the town.
    return bool(np.any(burning & town))

def first_town_arrival(timeline, town):
    for generation, grid in enumerate(timeline):

        if fire_reached_town(grid, town):
            return generation

    return None

def transition_function(grid, neighbourstates, neighbourcounts, burning_duration):
    """Function to apply the transition rules
    and return the new grid"""
    # unpack state counts for all unique states
    Chaparral_neighbours, Lake_neighbours, Dense_Forest_neighbours, Scrubland_neighbours, Burning_c_neighbours, Burning_df_neighbours, Burning_s_neighbours, Burnt_down_neighbours = neighbourcounts
    burning_neighbours = Burning_c_neighbours + Burning_df_neighbours + Burning_s_neighbours
    # identifies what the tile is
    is_chaparral = (grid == 0)
    is_dense_forest = (grid == 2)
    is_scrubland = (grid == 3)
    is_burning = (grid == 4) | (grid == 5) | (grid == 6)
    is_burning_chaparral = (grid == 4)
    is_burning_dense_forest = (grid == 5)
    is_burning_scrubland = (grid == 6)

    # Adds 1 to the duration if the cell is currently burning and checks if the cell should stop burning
    burning_duration[is_burning] += 1
    burnt_out = stops_burning(is_burning_chaparral, is_burning_dense_forest, is_burning_scrubland, burning_duration)

    # Original spread rate estimates below have been replaced by the new research-informed constants, leaving this here just in case we want to revert to these.

    # Spread rate of each state in km/min
    # Chaparral = 0.025
    # Dense Forest = 0.0088
    # Scrublan = 0.0025
    # each cell has an area of 0.015625km^2

    # New proposed spread rates based on my research:
    # Chaparral = 0.025 km/min (Stephens et al., 2008).
    # Dense Forest = 0.005 km/min (Perrakis et al., 2026).
    # Scrubland = 0.065 km/min (Cruz et al., 2024).
    # Lake = 0 km/min.
    # Each cell is 125 metres wide.
    # Assuming one minute per iteration, initial cardinal-neighbour
    # Ignition probability estimates are 0.20, 0.04 and 0.52.

    # initial fire spreading code wasn't working so still needs to be done

    # Initial probabilistic fire propagation implementation.
    # Calculate the probability of at least one successful ignition
    # from the surrounding burning cells, assuming independent attempts.
    # All neighbouring directions currently have equal influence, Wind needs factoring in and diagonal distance corrections are pending.

    chaparral_probability = 1 - (1 - CHAPARRAL_IGNITION_PROBABILITY) ** burning_neighbours
    dense_forest_probability = 1 - (1 - DENSE_FOREST_IGNITION_PROBABILITY) ** burning_neighbours
    scrubland_probability = 1 - (1 - SCRUBLAND_IGNITION_PROBABILITY) ** burning_neighbours

    random_values = np.random.random(grid.shape)

    starts_c_burning = is_chaparral & (random_values < chaparral_probability)
    starts_df_burning = is_dense_forest & (random_values < dense_forest_probability)
    starts_s_burning = is_scrubland & (random_values < scrubland_probability)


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
    return grid

def stops_burning(is_chaparral,is_dense_forest,is_scrubland, burning_duration):
    # Determines for each burning cell if they should burn out
    # numbers can be changed to accurately represent the data in the research

    # Scrubland burns out fastest, followed by chaparral and dense forest. The exact durations are provisional model parameters.

    burnt_out = (
        (is_chaparral & (burning_duration >= CHAPARRAL_BURN_DURATION)) |
        (is_dense_forest & (burning_duration >= DENSE_FOREST_BURN_DURATION)) |
        (is_scrubland & (burning_duration >= SCRUBLAND_BURN_DURATION))
    )

    return burnt_out

def main():
    """ Main function that sets up, runs and saves CA"""
    # Get the config object from set up
    config = setup(sys.argv[1:])

    # Makes the initial grid
    config.initial_grid = create_initial_grid(config, FIRE_START_LOCATION)

    town = create_town_mask(config)

    assert np.count_nonzero(town) == 400

    assert np.count_nonzero(config.initial_grid == 4) == 64

    assert not fire_reached_town(config.initial_grid, town)

    print("Ignition source:", FIRE_START_LOCATION)
    print("Grid dimensions:", config.grid_dims)
    print("Town cells:", np.count_nonzero(town))
    print("Initial burning cells:", np.count_nonzero(config.initial_grid == 4))

    # Makes a grid of the same size that stores how long each cell has been burning for
    burning_duration = np.zeros(config.grid_dims, dtype=int)

    # Create grid object using parameters from config + transition function
    grid = Grid2D(config, (transition_function, burning_duration))

    # Run the CA, save grid state every generation to timeline
    timeline = grid.run()

    # Save updated config to file
    config.save()
    # Save timeline to file
    utils.save(timeline, config.timeline_path)

if __name__ == "__main__":
    main()