:- dynamic(default_gpa/1).
default_gpa(2).

% Arithmetic

getGradePoints(Grade, Credits, Result):-
    Result is Grade * Credits.

getDefaultPoints(Credits, Result):-
    default_gpa(GPA), Result is Credits * GPA.

getGPA(TGP, TCR, GPA):-
    (TCR == 0 -> GPA is 0; GPA is TGP / TCR).

getTotals([], 0, 0).
getTotals([H|T], TGP, TCR):-
    getParams(H, GP, CR),
    getTotals(T, TailTGP, TailTCR),
    TGP is GP + TailTGP,
    TCR is CR + TailTCR.

getParams([H|T], GP, CR):-
    getCreds(T, CR),
    GP is H.

getCreds([H|_], CR):-
    CR is H.

% system admins
admin(admin).
admin(utech).
admin(main).

% programmes
programme('Computing').
programme('Civil Engineering').
programme('Cybersecurity').
programme('Information Technology').
programme('Mechnical Engineering').
programme('Computer Engineering').
programme('Electrical Engineering').

% programme directors
% (programme, directorEmail)
programme_director('Computing', 'smithfredrick21@gmail.com').
programme_director('Civil Engineering', 'xavierkirlew6@gmail.com').
programme_director('Cybersecurity', 'xavierkirlew6@gmail.com').
programme_director('Information Technology', 'xavierkirlew6@gmail.com').
programme_director('Mechnical Engineering', 'xavierkirlew6@gmail.com').
programme_director('Computer Engineering', 'xavierkirlew6@gmail.com').
programme_director('Electrical Engineering', 'xavierkirlew6@gmail.com').

% schools
school('SCIT').
school('SOE').
school('SHSS').

% faculties
% (containing faculty, school)
in_faculty('FENC', 'SCIT').
in_faculty('FENC', 'SOE').
in_faculty('FELS', 'SHSS').

% faculty admins
% (faculty, adminEmail)
faculty_admin('FENC', 'smithfredrick21@gmail.com').
faculty_admin('FELS', 'smithfredrick21@gmail.com').