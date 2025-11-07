import json
import random
from costs import check_hard_constraints, subjects_order_cost, empty_space_groups_cost, empty_space_teachers_cost, \
    free_hour
from model import Class, Classroom, Data


def load_data(file_path, teachers_empty_space, groups_empty_space, subjects_order):
    """
    Loads and processes input data, initialises helper structures.
    :param file_path: path to file with input data
    :param teachers_empty_space: dictionary where key = name of the teacher, values = list of rows where it is in
    :param groups_empty_space: dictionary where key = group index, values = list of rows where it is in
    :param subjects_order: dictionary where key = (name of the subject, index of the group), value = [int, int, int]
    where ints represent start times (row in matrix) for types of classes P, V and L respectively. If start time is -1
    it means that that subject does not have that type of class.
    :return: Data(groups, teachers, classes, classrooms)
    """
    with open(file_path) as file:
        data = json.load(file)

    # classes: dictionary where key = index of a class, value = class
    classes = {}
    # classrooms: dictionary where key = index, value = classroom name
    classrooms = {}
    # teachers: dictionary where key = teachers' name, value = index
    teachers = {}
    # groups: dictionary where key = name of the group, value = index
    groups = {}
    class_list = []

    for cl in data['Casovi']:
        new_group = cl['Grupe']
        new_teacher = cl['Nastavnik']

        # initialise for empty space of teachers
        if new_teacher not in teachers_empty_space:
            teachers_empty_space[new_teacher] = []

        new = Class(new_group, new_teacher, cl['Predmet'], cl['Tip'], cl['Trajanje'], cl['Ucionica'])
        # add groups
        for group in new_group:
            if group not in groups:
                groups[group] = len(groups)
                # initialise for empty space of groups
                groups_empty_space[groups[group]] = []

        # add teacher
        if new_teacher not in teachers:
            teachers[new_teacher] = len(teachers)
        class_list.append(new)

    # shuffle mostly because of teachers
    random.shuffle(class_list)
    # add classrooms
    for cl in class_list:
        classes[len(classes)] = cl

    # every class is assigned a list of classrooms he can be in as indexes (later columns of matrix)
    for type in data['Ucionice']:
        for name in data['Ucionice'][type]:
            new = Classroom(name, type)
            classrooms[len(classrooms)] = new

    # every class has a list of groups marked by its index, same for classrooms
    for i in classes:
        cl = classes[i]

        classroom = cl.classrooms
        index_classrooms = []
        # add classrooms
        for index, c in classrooms.items():
            if c.type == classroom:
                index_classrooms.append(index)
        cl.classrooms = index_classrooms

        class_groups = cl.groups
        index_groups = []
        for name, index in groups.items():
            if name in class_groups:
                # initialise order of subjects
                if (cl.subject, index) not in subjects_order:
                    subjects_order[(cl.subject, index)] = [-1, -1, -1]
                index_groups.append(index)
        cl.groups = index_groups

    return Data(groups, teachers, classes, classrooms)


def set_up(num_of_columns):
    """
    Sets up the timetable matrix and dictionary that stores free fields from matrix.
    :param num_of_columns: number of classrooms
    :return: matrix, free
    """
    w, h = num_of_columns, 60                                          # 5 (workdays) * 12 (work hours) = 60
    matrix = [[None for x in range(w)] for y in range(h)]
    free = []

    # initialise free dict as all the fields from matrix
    for i in range(len(matrix)):
        for j in range(len(matrix[i])):
            free.append((i, j))
    return matrix, free


def show_timetable(matrix, data):
    """
    Prints timetable matrix organized by divisions (Div-A, Div-B) in the requested format.
    """
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    hours = ['9:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00', '16:00', '17:00', '18:00', '19:00', '20:00']
    
    # Get all divisions from the groups
    divisions = set()
    for group_name in data.groups.keys():
        if group_name.startswith('Div-'):
            divisions.add(group_name)
        elif group_name.startswith('A') or group_name.startswith('B'):
            divisions.add('Div-' + group_name[0])
    
    divisions = sorted(list(divisions))
    
    # Print timetable for each division
    for division in divisions:
        print(f"\n{'='*80}")
        print(f"{division.upper():^80}")
        print(f"{'='*80}")
        
        # Print header row
        print(f"{'Time':<10}", end="")
        for day in days:
            print(f"{day:<14}", end="")
        print()
        print("-" * 80)
        
        # Print each time slot
        for hour_idx, hour in enumerate(hours):
            print(f"{hour:<10}", end="")
            
            for day in range(5):
                time_slot = day * 12 + hour_idx
                class_info = ""
                
                # Check all classrooms for this time slot
                for classroom in range(len(data.classrooms)):
                    class_id = matrix[time_slot][classroom]
                    if class_id is not None:
                        c = data.classes[class_id]
                        # Check if this class belongs to the current division
                        class_division = None
                        for group in c.groups:
                            group_name = list(data.groups.keys())[list(data.groups.values()).index(group)]
                            if group_name.startswith('Div-'):
                                class_division = group_name
                            elif group_name.startswith('A') or group_name.startswith('B'):
                                class_division = 'Div-' + group_name[0]
                        
                        if class_division == division:
                            class_info += f"{c.subject} "
                
                if class_info:
                    # Show just the subject names
                    print(f"{class_info.strip():<14}", end="")
                else:
                    print(f"{'FREE':<14}", end="")
            print()


def write_solution_to_file(matrix, data, filled, filepath, groups_empty_space, teachers_empty_space, subjects_order):
    """
    Writes statistics and schedule to file organized by divisions.
    """
    f = open('solution_files/sol_' + filepath, 'w')

    f.write('-------------------------- STATISTICS --------------------------\n')
    cost_hard = check_hard_constraints(matrix, data)
    if cost_hard == 0:
        f.write('\nHard constraints satisfied: 100.00 %\n')
    else:
        f.write('Hard constraints NOT satisfied, cost: {}\n'.format(cost_hard))
    f.write('Soft constraints satisfied: {:.02f} %\n\n'.format(subjects_order_cost(subjects_order)))

    empty_groups, max_empty_group, average_empty_groups = empty_space_groups_cost(groups_empty_space)
    f.write('TOTAL empty space for all GROUPS and all days: {}\n'.format(empty_groups))
    f.write('MAX empty space for GROUP in day: {}\n'.format(max_empty_group))
    f.write('AVERAGE empty space for GROUPS per week: {:.02f}\n\n'.format(average_empty_groups))

    empty_teachers, max_empty_teacher, average_empty_teachers = empty_space_teachers_cost(teachers_empty_space)
    f.write('TOTAL empty space for all TEACHERS and all days: {}\n'.format(empty_teachers))
    f.write('MAX empty space for TEACHER in day: {}\n'.format(max_empty_teacher))
    f.write('AVERAGE empty space for TEACHERS per week: {:.02f}\n\n'.format(average_empty_teachers))

    f_hour = free_hour(matrix)
    if f_hour != -1:
        f.write('Free term -> {}\n'.format(f_hour))
    else:
        f.write('NO hours without classes.\n')

    # Write the timetable organized by divisions
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    hours = ['9:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00', '16:00', '17:00', '18:00', '19:00', '20:00']
    
    # Get all divisions from the groups
    divisions = set()
    for group_name in data.groups.keys():
        if group_name.startswith('Div-'):
            divisions.add(group_name)
        elif group_name.startswith('A') or group_name.startswith('B'):
            divisions.add('Div-' + group_name[0])
    
    divisions = sorted(list(divisions))
    
    # Write timetable for each division
    for division in divisions:
        f.write(f"\n{'='*80}\n")
        f.write(f"{division.upper():^80}\n")
        f.write(f"{'='*80}\n")
        
        # Write header row
        f.write(f"{'Time':<10}")
        for day in days:
            f.write(f"{day:<14}")
        f.write("\n")
        f.write("-" * 80 + "\n")
        
        # Write each time slot
        for hour_idx, hour in enumerate(hours):
            f.write(f"{hour:<10}")
            
            for day in range(5):
                time_slot = day * 12 + hour_idx
                class_info = ""
                
                # Check all classrooms for this time slot
                for classroom in range(len(data.classrooms)):
                    class_id = matrix[time_slot][classroom]
                    if class_id is not None:
                        c = data.classes[class_id]
                        # Check if this class belongs to the current division
                        class_division = None
                        for group in c.groups:
                            group_name = list(data.groups.keys())[list(data.groups.values()).index(group)]
                            if group_name.startswith('Div-'):
                                class_division = group_name
                            elif group_name.startswith('A') or group_name.startswith('B'):
                                class_division = 'Div-' + group_name[0]
                        
                        if class_division == division:
                            class_info += f"{c.subject} "
                
                if class_info:
                    # Show just the subject names
                    f.write(f"{class_info.strip():<14}")
                else:
                    f.write(f"{'FREE':<14}")
            f.write("\n")

    # Write faculty assignment details
    f.write('\n\n' + '='*120 + '\n')
    f.write('FACULTY ASSIGNMENT DETAILS\n')
    f.write('='*120 + '\n')
    f.write(f"{'Sr No.':<10}{'Subject':<20}{'Faculty Member (Theory)':<30}{'Faculty Member (Lab/Tut)':<30}{'Venue for Lab/Tut':<20}\n")
    f.write('-'*120 + '\n')
    
    # Get unique subjects and their faculty assignments
    subjects_info = {}
    for class_id, class_info in data.classes.items():
        subject = class_info.subject
        if subject not in subjects_info:
            subjects_info[subject] = {
                'theory_faculty': set(),
                'lab_faculty': set(),
                'lab_venue': set()
            }
        
        if class_info.type == 'P':  # Theory
            subjects_info[subject]['theory_faculty'].add(class_info.teacher)
        elif class_info.type == 'V':  # Lab/Tutorial
            subjects_info[subject]['lab_faculty'].add(class_info.teacher)
            # Get lab venue
            for classroom_idx in class_info.classrooms:
                classroom_name = data.classrooms[classroom_idx].name
                subjects_info[subject]['lab_venue'].add(classroom_name)
    
    # Write subject information
    for i, (subject, info) in enumerate(subjects_info.items(), 1):
        theory_faculty = ', '.join(info['theory_faculty']) if info['theory_faculty'] else 'N/A'
        lab_faculty = ', '.join(info['lab_faculty']) if info['lab_faculty'] else 'N/A'
        lab_venue = ', '.join(info['lab_venue']) if info['lab_venue'] else 'N/A'
        
        f.write(f"{i:<10}{subject:<20}{theory_faculty:<30}{lab_faculty:<30}{lab_venue:<20}\n")

    f.close()


def show_statistics(matrix, data, subjects_order, groups_empty_space, teachers_empty_space):
    """
    Prints statistics.
    """
    cost_hard = check_hard_constraints(matrix, data)
    if cost_hard == 0:
        print('Hard constraints satisfied: 100.00 %')
    else:
        print('Hard constraints NOT satisfied, cost: {}'.format(cost_hard))
    print('Soft constraints satisfied: {:.02f} %\n'.format(subjects_order_cost(subjects_order)))

    empty_groups, max_empty_group, average_empty_groups = empty_space_groups_cost(groups_empty_space)
    print('TOTAL empty space for all GROUPS and all days: ', empty_groups)
    print('MAX empty space for GROUP in day: ', max_empty_group)
    print('AVERAGE empty space for GROUPS per week: {:.02f}\n'.format(average_empty_groups))

    empty_teachers, max_empty_teacher, average_empty_teachers = empty_space_teachers_cost(teachers_empty_space)
    print('TOTAL empty space for all TEACHERS and all days: ', empty_teachers)
    print('MAX empty space for TEACHER in day: ', max_empty_teacher)
    print('AVERAGE empty space for TEACHERS per week: {:.02f}\n'.format(average_empty_teachers))

    f_hour = free_hour(matrix)
    if f_hour != -1:
        print('Free term ->', f_hour)
    else:
        print('NO hours without classes.')