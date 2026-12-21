// TrikeLab — грузовой трицикл-концепт, компоновка v2 (2 передних колеса, 1 заднее)
// Улучшенная компоновка по результатам расчёта устойчивости:
//   колея 900 мм, база 1900 мм, сиденье перенесено вперёд (y=700 мм).
// Параметрическая инженерная концепция. НЕ дорожное транспортное средство,
// не прошедшее расчёт прочности и омологацию. Единицы: мм.
// Оси: X — поперёк, Y — вперёд, Z — вверх. Задняя ось в начале координат.

$fn = 36;

// --- параметры ---
wheelbase = 1900;        // база: задняя ось -> передняя ось
track = 900;             // колея передних колёс
wheel_d = 600;           // диаметр колеса (24")
tire = 55;               // ширина шины
frame_tube = 40;         // диаметр трубы рамы
cargo_start = 850;       // начало грузовой платформы
cargo_l = 1000;          // длина грузовой платформы
cargo_w = 700;           // ширина грузовой платформы
cargo_h = 450;           // высота борта
cargo_floor_z = 480;     // высота пола платформы
seat_z = 720;            // высота сиденья
seat_y = 700;            // положение сиденья (вперёд относительно v1)
handlebar_z = 1050;

module tube_between(p1, p2, d = frame_tube) {
    hull() {
        translate(p1) sphere(d = d);
        translate(p2) sphere(d = d);
    }
}

module wheel(x, y, z, w = tire) {
    translate([x, y, z]) rotate([0, 0, 90]) {
        // шина
        rotate_extrude() translate([wheel_d / 2 - w / 2, 0]) circle(d = w);
        // обод/ступица (упрощённо)
        cylinder(h = w * 0.5, d = wheel_d * 0.55, center = true);
        cylinder(h = w * 0.7, d = 60, center = true);
    }
}

// --- рама ---
module frame() {
    // продольная центральная балка от задней оси к передней
    tube_between([0, 0, wheel_d / 2], [0, wheelbase, wheel_d / 2]);
    // передняя поперечная балка (ось)
    tube_between([-track / 2, wheelbase, wheel_d / 2], [track / 2, wheelbase, wheel_d / 2], 30);
    // подкосы к платформе и боковые рельсы
    for (sx = [-1, 1]) {
        tube_between([sx * cargo_w * 0.35, seat_y, wheel_d / 2], [sx * cargo_w * 0.35, cargo_start + cargo_l * 0.5, cargo_floor_z], 30);
        tube_between([sx * cargo_w * 0.45, cargo_start, cargo_floor_z], [sx * cargo_w * 0.45, cargo_start + cargo_l, cargo_floor_z], 30);
    }
    // задняя вилка/маятник
    for (sx = [-1, 1]) {
        tube_between([sx * 80, 0, wheel_d / 2], [0, seat_y - 80, seat_z - 150], 25);
    }
    // подседельная труба
    tube_between([0, seat_y, wheel_d / 2], [0, seat_y, seat_z], 35);
    // рулевая колонка
    tube_between([0, wheelbase - 120, wheel_d / 2], [0, wheelbase - 220, handlebar_z], 30);
    // руль
    tube_between([-260, wheelbase - 220, handlebar_z], [260, wheelbase - 220, handlebar_z], 22);
}

module cargo_box() {
    // основание
    translate([-cargo_w / 2, cargo_start, cargo_floor_z])
        cube([cargo_w, cargo_l, 30]);
    // борта
    translate([-cargo_w / 2, cargo_start, cargo_floor_z + 30])
        cube([20, cargo_l, cargo_h]);
    translate([cargo_w / 2 - 20, cargo_start, cargo_floor_z + 30])
        cube([20, cargo_l, cargo_h]);
    translate([-cargo_w / 2, cargo_start, cargo_floor_z + 30])
        cube([cargo_w, 20, cargo_h]);
    translate([-cargo_w / 2, cargo_start + cargo_l - 20, cargo_floor_z + 30])
        cube([cargo_w, 20, cargo_h]);
}

module seat() {
    translate([-180, seat_y - 80, seat_z])
        cube([360, 380, 60]);
    translate([-180, seat_y - 110, seat_z + 40])
        cube([360, 60, 300]);
}

module battery_box() {
    // аккумуляторный отсек под сиденьем (концепт)
    translate([-150, seat_y - 120, 320])
        cube([300, 260, 200]);
}

module assembly() {
    frame();
    cargo_box();
    seat();
    battery_box();
    // колёса: два передних и одно заднее
    wheel(-track / 2, wheelbase, wheel_d / 2);
    wheel(track / 2, wheelbase, wheel_d / 2);
    wheel(0, 0, wheel_d / 2, tire + 20);
}

assembly();
