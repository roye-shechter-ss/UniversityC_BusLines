#include "sort_bus_lines.h"
#include <string.h>

/**
 * @file sort_bus_lines.c
 * @brief Implementation of sorting algorithms for BusLine structures.
 * * This file provides the logic for:
 * - Bubble Sort: Used specifically for lexicographical sorting by bus name.
 * - Quick Sort: Used for efficient sorting of numeric fields (distance, duration, frequency).
 * - Pointer Arithmetic: All implementations strictly use pointer arithmetic instead of
 * array indexing as per course requirements.
 */
void run_tests(BusLine *start, BusLine *end);
void bus_bubble_sort(BusLine *start, BusLine *end) {
    int n = (int)(end - start + 1);
    for (int i = 0; i < n - 1; i++) {
        for (BusLine *p = start; p < end - i; p++) {
            if (strcmp(p->name, (p + 1)->name) > 0) {
                BusLine temp = *p;
                *p = *(p + 1);
                *(p + 1) = temp;
            }
        }
    }
}

BusLine* partition(BusLine *start, BusLine *end, SortType sort_type) {
    BusLine *pivot = end, *i = start - 1;
    for (BusLine *j = start; j < end; j++) {
        int cond = 0;
        if (sort_type == DISTANCE) {
            cond = (j->distance <= pivot->distance);
        } else if (sort_type == DURATION) {
            cond = (j->duration <= pivot->duration);
        } else {
            cond = (j->frequency <= pivot->frequency);
        }

        if (cond) {
            if (i < start) { i = start; } else { i++; }
            BusLine tmp = *i;
            *i = *j;
            *j = tmp;
        }
    }
    if (i < start) { i = start; } else { i++; }
    BusLine tmp = *i;
    *i = *end;
    *end = tmp;
    return i;
}

void bus_quick_sort(BusLine *start, BusLine *end, SortType sort_type) {
    if (start < end) {
        BusLine *p = partition(start, end, sort_type);
        bus_quick_sort(start, p - 1, sort_type);
        bus_quick_sort(p + 1, end, sort_type);
    }
}