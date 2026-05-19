
#define MAX_BUFFER 60
#define MIN_DIST 0
#define MAX_DIST 1000
#define MIN_DUR 10
#define MAX_DUR 100
#define MIN_FREQ 1
#define MAX_FREQ 50
#define FIELDS_REQ 4

/**
 * Helper function to parse and validate a single bus line.
 * Extracts logic to reduce main function size.
 */
int parse_line(char *buffer, BusLine *curr) {
    char t_name[NAME_LEN] = "";
    int t_dist = 0, t_dur = 0, t_freq = 0;
    int parsed = sscanf(buffer, "%20[^,],%d,%d,%d", t_name, &t_dist, &t_dur, &t_freq);

    if (parsed != FIELDS_REQ) {
        printf("Error: input must have 4 fields\n");
        return 0;
    }
    for (int i = 0; i < (int)strlen(t_name); i++) {
        if (!((t_name[i] >= 'a' && t_name[i] <= 'z') || (t_name[i] >= '0' && t_name[i] <= '9'))) {
            printf("Error: bus name should contain only digits and small chars\n");
            return 0;
        }
    }
    if (t_dist < MIN_DIST || t_dist > MAX_DIST) {
        printf("Error: distance should be an integer between 0 and 1000 (includes)\n");
        return 0;
    }
    if (t_dur < MIN_DUR || t_dur > MAX_DUR) {
        printf("Error: duration should be an integer between 10 and 100 (includes)\n");
        return 0;
    }
    if (t_freq < MIN_FREQ || t_freq > MAX_FREQ) {
        printf("Error: frequency should be an integer between 1 and 50 (includes)\n");
        return 0;
    }

    strcpy(curr->name, t_name);
    curr->distance = t_dist;
    curr->duration = t_dur;
    curr->frequency = t_freq;
    return 1;
}

int main (int argc, char *argv[]) {
    if (argc != 2 || (strcmp(argv[1], "by_duration") != 0 && strcmp(argv[1], "by_distance") != 0 &&
                  strcmp(argv[1], "by_frequency") != 0 && strcmp(argv[1], "by_name") != 0 && strcmp(argv[1], "test") != 0)) {
        printf("Usage: please provide exactly one valid argument\n");
        return EXIT_FAILURE;
    }

    char input_buffer[MAX_BUFFER];
    int num_lines = 0;

    // Loop until a positive integer is entered
    while (1) {
        printf("Enter number of lines. Then enter\n");
        if (!fgets(input_buffer, MAX_BUFFER, stdin)) return EXIT_FAILURE;
        if (sscanf(input_buffer, "%d", &num_lines) == 1 && num_lines > 0) {
            break;
        }
        printf("Error: number of lines should be a positive integer\n");
    }

    BusLine *bus_array = malloc(num_lines * sizeof(BusLine));
    if (bus_array == NULL) return EXIT_FAILURE;

    int valid_lines = 0;
    while (valid_lines < num_lines) {
        printf("Enter line info. Then enter\n");
        if (!fgets(input_buffer, MAX_BUFFER, stdin)) break;

        if (parse_line(input_buffer, bus_array + valid_lines)) {
            valid_lines++;
        }
    }

    BusLine *end = bus_array + num_lines - 1;
    if (strcmp(argv[1], "by_name") == 0) { bus_bubble_sort(bus_array, end); }
    else if (strcmp(argv[1], "by_distance") == 0) { bus_quick_sort(bus_array, end, DISTANCE); }
    else if (strcmp(argv[1], "by_duration") == 0) { bus_quick_sort(bus_array, end, DURATION); }
    else if (strcmp(argv[1], "by_frequency") == 0) { bus_quick_sort(bus_array, end, FREQUENCY); }
    else if (strcmp(argv[1], "test") == 0) { run_tests(bus_array, end); }

    if (strcmp(argv[1], "test") != 0) {
        for (BusLine *p = bus_array; p <= end; p++) {
            printf("%s,%d,%d,%d\n", p->name, p->distance, p->duration, p->frequency);
        }
    }

    free(bus_array);
    return EXIT_SUCCESS;
}