-- A pretend game for the tests. The player moves by the engine's own rules (CActor in the Modded Exes'
-- source, 2026.12.21): which keys make which state, when running turns into walking, sprinting or a
-- low crouch, when a jump begins and ends, and what speed, lean and eye height come of it. The mod's
-- real scripts run on top, and a pretend keyboard gives letters and controller values the way a
-- Keychron Q6 HE does. pretend_game.py loads it.

local band, bor, bnot, bxor = bit.band, bit.bor, bit.bnot, bit.bxor
local FWD, BACK, LEFT, RIGHT, CROUCH, ACCEL = 1, 2, 4, 8, 16, 32
local JUMP, FALL, LANDING, CLIMB, SPRINT, LLOOK, RLOOK = 128, 256, 512, 2048, 4096, 8192, 16384
local MOVE, LOOK = 15, 24576
local function has(m, f) return band(m, f) ~= 0 end
local function without(m, f) return band(m, bnot(f)) end

W = {
    now = 5000, clock = 0, dt = 17, started = false,        -- now: the game's time, which stands still in a pause; clock: the player's
    async = 0,                                              -- the game's as well, but at any moment, not only once a frame
    work = 0.2,                                             -- so much of a frame has passed when the keys have their turn, after the player's update
    keys_first = false,                                     -- they have it before that, as with mt_schedulerRT 1 in the Modded Exes
    paused = false, main_menu = nil, vehicle = false, car = "",     -- car: what the car hears of the keys
    get_in = false,                                         -- true: the player does, as by the use key, right after the keys' next turn
    toggle = { g_crouch_toggle = true, g_sprint_toggle = true, g_walk_toggle = false, g_lookout_toggle = false },
    wish = 0, real = 0,                                     -- mstate_wishful, mstate_real
    walk_accel = 11.5, run = 2.41, run_back = 1.33, walk_back = 0.61, crouch = 0.45, climb = 0.5, sprint = 2.08, sprint_strafe = 0.8,
    look = 1, box = 0, boxes = {}, eyes = nil, lean = 0, speed = 0,
    zoom = false, tired = false, ladder = false, ceiling = nil,
    air = false, dead = false,                              -- a test holds the player in the air, or kills them
    wall = false,                                           -- or stands them against something, so they get nowhere
    jump_speed = 6.85, y = 0, rise = 0, landed = false,     -- how high above the ground, and how fast upward
    jump_time = 0, jump_used = false, fall_time = 0.2, land_time = 0,       -- m_fJumpTime, m_bJumpKeyPressed, ...
    x = 3, z = 4, drift = 0, pitch = 0,                     -- where the player stands; how fast they really go; how far they look up
    way_x = 0, way_z = 1,                                   -- which way they go: to the right and ahead. They always look along z
    blocks = {},                                            -- what the level has besides ground and ceiling
    ini = {}, options = {}, log = {}, console = {}, trace = {}, screen = nil, input_off = false, menu = false, events = {},
    keys = {}, letters = {}, pads = {}, pad_log = {}, lag = 0, analog = true, no_xinput = false, reads = 0,
    types = true,                                           -- false: a key that is on the controller sends no letter, as on some keyboards
    calls = {},                                             -- what scripts have asked for in every frame: { condition, action }
}

---------------------------------------------------------------- the player, as CActor moves them

local function set_box(n, offset)
    local function y(what)
        local v = W.ini["ph_box" .. n .. "_" .. what]
        if not v then W.fatal = "no ph_box" .. n .. "_" .. what error("FATAL: " .. W.fatal) end
        return tonumber(v:match("^[^,]+,%s*([^,]+)"))
    end
    local center, size = offset or y("center"), y("size") + 0.025 + (offset or 0)
    W.boxes[n] = { low = center - size, high = center + size }
    W.aabb = W.boxes[n]                                     -- the engine makes a changed box the one in use for the camera
end
local function activate(n)                                  -- ActivateBoxDynamic
    if W.box == n then return true end
    if W.ceiling and W.boxes[n].high > W.ceiling then
        W.aabb = W.boxes[W.box]                             -- a failed try puts the old box back
        return false
    end
    W.box, W.aabb = n, W.boxes[n]
    return true
end
local function accelerated(m)                               -- isActorAccelerated: runs unless something says walk
    local run = not has(m, ACCEL)
    if has(m, CROUCH + CLIMB) then return run end
    return run and not (has(m, LOOK) or W.zoom)
end

local function in_air() return W.air or W.y > 0 end

local function check_controls(wf)                           -- g_cl_CheckControls
    if not has(W.real, FALL) and in_air() then
        W.fall_time = W.fall_time - W.dt / 1000
        if W.fall_time <= 0 then
            W.fall_time = 0.2
            W.real = without(bor(W.real, FALL), JUMP)
        end
    end
    local x, z = 0, 0
    if has(wf, FWD) then z = z + 1 end
    if has(wf, BACK) then z = z - 1 end
    local side = has(wf, SPRINT) and 0.5 or 1
    if has(wf, LEFT) then x = x - side end
    if has(wf, RIGHT) then x = x + side end
    W.speed = 0
    if in_air() then return end
    if not has(W.real, CROUCH) and has(wf, CROUCH) then
        if has(W.real, CLIMB) then
            wf = without(wf, CROUCH)
        elseif activate(accelerated(wf) and 1 or 2) then
            W.real = bor(W.real, CROUCH)
        end
    end
    W.jump_time = W.jump_time - W.dt / 1000
    if has(wf, JUMP) and not (W.tired or W.zoom or W.jump_used or has(W.real, JUMP) or W.jump_time > 0) then     -- CanJump
        W.real = bor(W.real, JUMP)
        W.jump_used, W.jump_time, W.rise = true, 0.3, W.ladder and 0 or W.jump_speed
        W.send("actor_on_jump")
    end
    local keep = MOVE + ACCEL
    if has(W.real, CROUCH) then
        if not accelerated(W.real) and accelerated(wf) and not activate(1) then keep = MOVE end
        if accelerated(W.real) and not accelerated(wf) and activate(2) then W.real = without(W.real, ACCEL) end
    end
    local can_sprint = not W.tired and not W.zoom and not has(W.real, LOOK) and has(wf, FWD)
    if has(wf, SPRINT) and not can_sprint then wf = without(wf, SPRINT) end
    W.real = bor(without(W.real, keep + SPRINT), band(wf, keep + SPRINT))
    if not has(W.real, FWD) or has(W.real, CROUCH + CLIMB) or not accelerated(wf) then
        W.real = without(W.real, SPRINT)
        if not (has(W.real, CROUCH) and not has(wf, CROUCH)) then W.wish = without(W.wish, SPRINT) end
    end
    if z == 0 then W.real = without(W.real, FWD + BACK) end  -- opposite keys
    if x == 0 then W.real = without(W.real, LEFT + RIGHT) end
    if not has(W.real, MOVE) then return end
    local scale = W.walk_accel
    if accelerated(W.real) and not W.tired and not W.zoom then
        scale = scale * (has(W.real, BACK) and W.run_back or W.run)
    elseif has(W.real, BACK) then
        scale = scale * W.walk_back
    end
    if has(W.real, CROUCH) then scale = scale * W.crouch end
    if has(W.real, CLIMB) then scale = scale * W.climb end
    if has(W.real, SPRINT) then
        scale = scale * W.sprint
        if has(W.real, LEFT + RIGHT) then scale = scale * W.sprint_strafe end
    end
    local far = math.sqrt(x * x + z * z)                    -- as fast in every direction
    W.speed, W.way_x, W.way_z = scale, x / far, z / far
end

local function fly()                                        -- g_Physics
    local t, was_up = W.dt / 1000, W.held_up
    W.held_up = W.air
    W.landed = was_up and not W.air
    if W.air or (W.y == 0 and W.rise == 0) then return end
    W.y, W.rise = W.y + W.rise * t - 9.81 * t * t, W.rise - 19.62 * t
    local top = W.ceiling and math.max(0, W.ceiling - W.boxes[W.box].high)
    if top and W.y > top then W.y, W.rise = top, math.min(0, W.rise) end
    if W.y <= 0 then W.y, W.rise, W.landed = 0, 0, true end
end

local function validate()                                   -- g_cl_ValidateMState
    local look = band(W.wish, LOOK)
    W.real = bor(without(W.real, LOOK), look == LOOK and 0 or look)
    if has(W.real, JUMP + FALL + LANDING) then W.real = without(W.real, LOOK) end
    if has(W.real, LANDING) then
        W.land_time = W.land_time - W.dt / 1000
        if W.land_time <= 0 then W.real = without(W.real, LANDING + FALL + JUMP) end
    end
    if W.landed then
        if has(W.real, FALL) then
            W.real, W.land_time = bor(W.real, LANDING), 0.1
            W.send("actor_on_land")
        end
        W.jump_used, W.jump_time = true, 0.3
        W.real = without(W.real, FALL + JUMP)
    end
    if not has(W.wish, JUMP) then W.jump_used = false end
    -- who hardly moves has no direction, whatever keys are down: against something, or when creeping
    if W.drift < 0.2 and not has(W.real, JUMP + FALL + LANDING) then W.real = without(W.real, MOVE) end
    if not in_air() and has(W.real, JUMP) and 0.3 - W.jump_time > 0.1 then
        W.real, W.jump_time = without(W.real, JUMP), 0.3
    end
    if W.ladder then
        W.real = without(bor(W.real, CLIMB), SPRINT)
    else
        W.real = without(W.real, CLIMB)
    end
    if has(W.real, CROUCH) and (not has(W.wish, CROUCH) or has(W.real, CLIMB)) and activate(0) then
        W.real = without(W.real, CROUCH)
    end
    if W.tired and accelerated(W.real) then W.real = bxor(W.real, ACCEL) end
end

local callbacks = {}
local function send(name, ...)
    for _, f in ipairs(callbacks[name] or {}) do f(...) end
end
W.send = send

local function scripts()
    if not W.started then
        W.started = true
        send("actor_on_first_update")
    end
    if not W.dead then send("actor_on_update") end
end

local function update()                                     -- shedule_Update
    if W.vehicle then return scripts() end                  -- in a car or at a mounted gun nothing moves the player, and their state stays
    check_controls(W.wish)
    W.tilt = (has(W.real, LLOOK) and -45 or has(W.real, RLOOK) and 45 or 0) * W.look
    W.lean = W.lean + (W.tilt - W.lean) * math.min(1, 0.008 * W.dt)
    if not in_air() then W.drift = W.wall and 0 or W.speed * 0.0935 end         -- meters a second, as measured in the game
    W.x, W.z = W.x + W.drift * W.dt / 1000 * W.way_x, W.z + W.drift * W.dt / 1000 * W.way_z
    fly()
    validate()
    W.wish = without(W.wish, MOVE)
    if not W.toggle.g_crouch_toggle then W.wish = without(W.wish, CROUCH) end
    if not W.toggle.g_walk_toggle then W.wish = without(W.wish, ACCEL) end
    if not W.toggle.g_sprint_toggle then W.wish = without(W.wish, SPRINT) end
    if not W.toggle.g_lookout_toggle then W.wish = without(W.wish, LOOK) end
    scripts()
    -- the camera goes to the height of the box in use, a little every frame
    W.eye_goal = tonumber(W.ini.camera_height_factor) * (W.aabb.high - W.aabb.low - 0.05)
    W.eyes = W.eyes and W.eyes + (W.eye_goal - W.eyes) * 0.004 * W.dt or W.eye_goal
end

---------------------------------------------------------------- the keys, as the engine hands them on

ACTIONS = { "kCROUCH", "kACCEL", "kSPRINT_TOGGLE", "kFWD", "kBACK", "kL_STRAFE", "kR_STRAFE", "kL_LOOKOUT", "kR_LOOKOUT", "kUSE", "kJUMP" }
key_bindings = {}
for i, name in ipairs(ACTIONS) do key_bindings[name] = i + 4 end
KEYS = { W = 17, S = 31, A = 30, D = 32, Q = 16, E = 18, Ctrl = 29, Shift = 42, X = 45, Up = 200, F = 33, Space = 57 }
W.bind = { kFWD = { 17, 200 }, kBACK = { 31, 0 }, kL_STRAFE = { 30, 0 }, kR_STRAFE = { 32, 0 }, kL_LOOKOUT = { 16, 0 }, kR_LOOKOUT = { 18, 0 },
    kCROUCH = { 29, 0 }, kSPRINT_TOGGLE = { 42, 0 }, kACCEL = { 0, 0 }, kUSE = { 33, 0 }, kJUMP = { 57, 0 } }

function dik_to_bind(dik)
    for _, name in ipairs(ACTIONS) do
        local b = W.bind[name]
        if dik ~= 0 and (b[1] == dik or b[2] == dik) then return key_bindings[name] end
    end
    return 0
end
-- With one argument it is known to work; whether it then looks at the second slot too is not, so the
-- tests try both.
function bind_to_dik(action, ...)
    assert(select("#", ...) == 0, "No matching overload found")
    for name, b in pairs(W.bind) do
        if key_bindings[name] == action then return b[1] ~= 0 and b[1] or W.first_slot_only and 0 or b[2] end
    end
end

-- level_input.script asks the scripts first, and has one table for their answers
local flags = {}
local function allowed(name, dik)
    flags.ret_value = true
    send(name, dik, dik_to_bind(dik), W.input_off, flags)
    return flags.ret_value and not W.input_off
end

-- The scripts hear of every key first. true if the player doesn't: a window has the keys, the game is paused, or
-- they go to the car.
function W.stopped() return W.paused or W.main_menu == "open" or W.closing or false end
local function not_for_player(what, dik)
    if W.menu or W.stopped() then return true end
    if W.vehicle and dik_to_bind(dik) ~= key_bindings.kUSE then
        for name, id in pairs(key_bindings) do
            if id == dik_to_bind(dik) and what ~= "" then W.car = W.car .. what .. name .. " " end
        end
        return true
    end
    return false
end

local function press(dik)
    if not allowed("on_before_key_press", dik) then return end
    send("on_key_press", dik)
    if not_for_player("+", dik) then return end
    local a = dik_to_bind(dik)
    if a == key_bindings.kJUMP then W.wish = bor(W.wish, JUMP)
    elseif a == key_bindings.kSPRINT_TOGGLE and W.toggle.g_sprint_toggle then
        if W.toggle.g_walk_toggle then W.wish = without(W.wish, ACCEL) end
        if W.toggle.g_crouch_toggle then W.wish = without(W.wish, CROUCH) end
        W.wish = bxor(W.wish, SPRINT)
    elseif a == key_bindings.kCROUCH and W.toggle.g_crouch_toggle then W.wish = bxor(W.wish, CROUCH)
    elseif a == key_bindings.kACCEL and W.toggle.g_walk_toggle then W.wish = bxor(W.wish, ACCEL)
    elseif a == key_bindings.kL_LOOKOUT and W.toggle.g_lookout_toggle then W.wish = bxor(without(W.wish, RLOOK), LLOOK)
    elseif a == key_bindings.kR_LOOKOUT and W.toggle.g_lookout_toggle then W.wish = bxor(without(W.wish, LLOOK), RLOOK)
    end
end
local HOLD = { kFWD = FWD, kBACK = BACK, kL_STRAFE = LEFT, kR_STRAFE = RIGHT, kCROUCH = CROUCH, kACCEL = ACCEL,
    kSPRINT_TOGGLE = SPRINT, kL_LOOKOUT = LLOOK, kR_LOOKOUT = RLOOK }
local TOGGLE = { kCROUCH = "g_crouch_toggle", kACCEL = "g_walk_toggle", kSPRINT_TOGGLE = "g_sprint_toggle",
    kL_LOOKOUT = "g_lookout_toggle", kR_LOOKOUT = "g_lookout_toggle" }
local AGAIN = {}                                            -- pressed once more after the game's menu: CLevel::IR_OnActivate
for name in pairs(HOLD) do AGAIN[key_bindings[name]] = name ~= "kSPRINT_TOGGLE" end
local function release(dik)
    if not allowed("on_before_key_release", dik) then return end
    send("on_key_release", dik)
    if not not_for_player("-", dik) and dik_to_bind(dik) == key_bindings.kJUMP then W.wish = without(W.wish, JUMP) end
end
local function hold(dik)
    if not allowed("on_before_key_hold", dik) then return end
    send("on_key_hold", dik)
    if not_for_player("", dik) then return end
    for name, bits in pairs(HOLD) do
        if key_bindings[name] == dik_to_bind(dik) and not (TOGGLE[name] and W.toggle[TOGGLE[name]]) then W.wish = bor(W.wish, bits) end
    end
end

---------------------------------------------------------------- the keyboard

-- moves a key to a depth (0 to 1) within so many ms; its letter comes at "point" and goes below "off"
function W.move_key(name, depth, ms, point, off)
    local k = W.keys[name] or { at = 0, letter = false }
    k.goal, k.rate, k.point, k.off = depth, math.abs(depth - k.at) / math.max(1, ms), point, off
    W.keys[name] = k
end

-- The player switches to another window: the game forgets which keys are down and tells nobody. One that is still
-- down when they come back has to be pressed anew.
function W.lose_focus()
    for _, k in pairs(W.keys) do k.lost, k.letter = k.letter or k.lost, false end
end

-- which control each key is on, as set in the keyboard's software
W.where = { W = "ls_up", S = "ls_down", A = "ls_left", D = "ls_right", Q = "rs_left", E = "rs_right", Ctrl = "lt" }

-- what the keyboard's controller shows: 40 steps of travel, two keys to an axis, a circle for each stick
local function controller()
    local on = {}
    for name, control in pairs(W.where) do
        on[control] = W.analog and math.floor((W.keys[name] and W.keys[name].at or 0) * 40 + 0.001) / 40 or 0
    end
    local function d(control) return on[control] or 0 end
    local function stick(name)
        local left, right, up, down = d(name .. "_left"), d(name .. "_right"), d(name .. "_up"), d(name .. "_down")
        local x, y = right > left and right or -left, up > down and up or -down
        local out = math.sqrt(x * x + y * y)
        if out > 1.008 then x, y = x * 1.102 / out, y * 1.102 / out end
        local function int(v) return math.floor(math.max(-1, math.min(1, v)) * 32767) end
        return int(x), int(y)
    end
    local lx, ly = stick("ls")
    local rx, ry = stick("rs")
    return { lt = math.floor(d("lt") * 255), rt = math.floor(d("rt") * 255), lx = lx, ly = ly, rx = rx, ry = ry }
end

-- A gamepad's stick, "l" or "r": pushed this way, in degrees clockwise from straight ahead, and this far, 0 to 1. The other
-- controls of pad n stay as they are.
function W.push(degrees, far, stick, n)
    local pad, a = W.pads[n or 1], math.rad(degrees)
    local function int(v) return math.max(-32767, math.min(32767, math.floor(v * far * 32767 + 0.5))) end
    pad[(stick or "l") .. "x"], pad[(stick or "l") .. "y"] = int(math.sin(a)), int(math.cos(a))
end

local function pass(ms)                                     -- the player's fingers don't wait for the game
    W.clock = W.clock + ms
    if not W.halted then W.async = W.async + ms end
    for _, k in pairs(W.keys) do
        local step = k.rate * ms
        k.at = math.abs(k.goal - k.at) <= step and k.goal or k.at + (k.goal > k.at and step or -step)
    end
    table.insert(W.pad_log, controller())
    if #W.pad_log > 24 then table.remove(W.pad_log, 1) end
end

local function input()                                      -- CInput: what has changed, then every key that is down
    local down, changed = {}, {}
    W.letters = {}
    for name, k in pairs(W.keys) do
        if k.at < k.off then k.lost = nil end
        local letter = not k.lost and (W.types or not W.where[name]) and k.at >= (k.letter and k.off or k.point)
        if letter ~= k.letter then changed[#changed + 1] = KEYS[name] end
        k.letter = letter
        if letter then
            down[#down + 1] = KEYS[name]
            W.letters[KEYS[name]] = true
        end
    end
    table.sort(changed)
    table.sort(down)
    if W.main_menu == "open" then return end                -- the menu has the keys
    -- It has just closed. First the level hears of the keys that are down as if they were pressed now, while it is still
    -- paused. By Esc they are heard of once more in this frame, as ever; by the mouse, which comes last, only in the next.
    if W.in_menu then
        W.in_menu, W.closing = nil, true
        for _, dik in ipairs(down) do if AGAIN[dik_to_bind(dik)] then press(dik) end end
        W.closing, changed = nil, {}
        if W.by_mouse then return end
    end
    for _, dik in ipairs(changed) do (W.letters[dik] and press or release)(dik) end
    -- Esc opens the game's menu at once, and its scripts say so. The keys that are down are still heard of in this
    -- frame. Then the menu takes over, and the level hears that all of them were let go of, though none was.
    if W.main_menu == "opens" then
        W.main_menu, W.in_menu = "open", true
        send("main_menu_on_init")
        for _, dik in ipairs(down) do hold(dik) end
        for _, dik in ipairs(down) do release(dik) end
        return
    end
    for _, dik in ipairs(down) do hold(dik) end
end

-- level.add_call: the condition is asked in every frame, in a pause too, and once it is true the action follows, and that is
-- all. The game's menu takes the level out of the frame (CLevel::OnFrame, CPHCommander::update).
local function calls()
    if W.main_menu == "open" then return end
    local going = {}
    for _, c in ipairs(W.calls) do
        local done = c[1]()
        assert(type(done) == "boolean", "not a condition")
        if done then c[2]() else going[#going + 1] = c end
    end
    W.calls = going
end

-- In every frame of the engine the time goes on, then the player is updated, then the keys come, and the level's own calls
-- are last (IGame_Persistent, which updates the player, is before CInput in seqFrame, and CLevel after it). So the keys
-- have the time of the update before them, not of the one after them. A frame here goes from one update to the next. A pause
-- ends among the keys too: those that are down are heard of once more after its end, and only then there is an update.
-- With keys_first the player is updated on another thread, after the keys and with their time.
function W.frame()
    local ends = W.clock + W.dt
    axr_main.weapon_is_zoomed = W.zoom
    if W.keys_first and not W.halted then W.now = W.now + W.dt end
    pass(W.dt * W.work)
    input()
    if W.get_in then W.get_in, W.vehicle = false, true end
    calls()
    pass(W.dt * (1 - W.work))
    W.clock, W.halted = ends, W.stopped()
    if W.halted then return end
    if not W.keys_first then W.now = W.now + W.dt end
    update()
    if W.after_update then W.after_update() end
    W.trace[#W.trace + 1] = { t = W.now, speed = W.speed, real = W.real, box = W.box, eyes = W.eyes, eye_goal = W.eye_goal, tilt = W.tilt,
        lean = W.lean, accel = W.walk_accel, y = W.y }
end

---------------------------------------------------------------- what scripts see

package.loaded.ffi = {
    cdef = function() end,
    load = function(name)
        if W.no_xinput then error("no " .. name) end
        return { hall_keys_get_state = function(i, st)
            W.reads = W.reads + 1
            local pad = W.pads[i + 1]
            if not pad then return 1167 end
            -- lag > 0: the values come that many frames after the letters
            if pad == "keyboard" then pad = W.pad_log[math.max(1, #W.pad_log - 2 * W.lag)] or controller() end
            for k, v in pairs({ lt = 0, rt = 0, lx = 0, ly = 0, rx = 0, ry = 0 }) do st.pad[k] = pad[k] or v end
            return 0
        end }
    end,
    new = function() return { packet = 0, pad = {} } end,
}

function time_global() return W.now end
function time_global_async() return math.floor(W.async) end
function bit_and(a, b) return band(a, b) end
function printf(fmt, ...)
    local args, i = { ... }, 0
    W.log[#W.log + 1] = (fmt:gsub("%%s", function() i = i + 1 return tostring(args[i]) end))
end
-- how far creatures hear a kind of sound: at least and at most, in meters, for all that start (CSoundRender_Core::ai_range)
snd_type = { monster_step = 536903680 }
W.ranges = {}
function set_sound_ai_range(kind, least, most)
    W.ranges[kind] = (least > 0 or most > 0) and { least, most } or nil
end
function clear_sound_ai_ranges() W.ranges = {} end
-- one of the player's own steps, power being how loud it is: how far it carries
function W.step(power)
    local flags, range, meters = { ret_value = true }, nil, 30
    send("actor_on_footstep", "materials\\earth", power, true, flags)
    range = W.ranges[snd_type.monster_step] or { 0, 0 }
    if range[1] > 0 then meters = math.max(meters, range[1]) end
    if range[2] > 0 then meters = math.min(meters, range[2]) end
    return flags.ret_value and meters or 0
end

function RegisterScriptCallback(name, f)
    callbacks[name] = callbacks[name] or {}
    table.insert(callbacks[name], f)
end
function get_console_cmd(kind, name)
    assert(kind == 1 and W.toggle[name] ~= nil, "unknown console variable " .. tostring(name))
    return W.toggle[name]
end
function key_state(dik) return W.letters[dik] and 1 or 0 end
function exec_console_cmd(cmd)
    local toggle, to = cmd:match("^(g_%a+_toggle) (o%a+)$")
    if toggle then
        assert(W.toggle[toggle] ~= nil and (to == "on" or to == "off"), cmd)
        W.toggle[toggle] = to == "on"
        return
    end
    W.console[#W.console + 1] = cmd
    local verb, action, key = cmd:match("^(%S+) (%S+) ?(%S*)$")
    assert(action == "accel", cmd)
    if verb == "bind" then W.bind.kACCEL[1] = 1000 + assert(tonumber(key:match("^kCUSTOM(%d%d?)$")), "unknown key " .. key)
    elseif verb == "unbind" then W.bind.kACCEL[1] = 0
    else error("unknown command " .. cmd) end
end
level = {
    actor_moving_state = function() return W.real end,
    press_action = function(dik) press(dik) end,
    hold_action = function(dik) hold(dik) end,
    release_action = function(dik) release(dik) end,
    add_call = function(condition, action) W.calls[#W.calls + 1] = { condition, action } end,
}
function GetEvent(name) return W.events[name] end
local function vec(x, y, z)
    return { x = x or 0, y = y or 0, z = z or 0, set = function(self, a, b, c) self.x, self.y, self.z = a, b, c return self end }
end
vector = vec
-- Something solid ahead of the player, from this far to that far away and between two heights above the ground.
function W.block(near, far, low, high, material, upright)
    W.blocks[#W.blocks + 1] = { near = W.z + near, far = W.z + far, low = 10 + low, high = 10 + high, material = material, upright = upright }
end
-- The level is as seen from the side: along z, where the player looks, and up. The ground is 10 m up. As in
-- the game, a ray that starts inside of something doesn't see it from there.
local function cast(z, y, dz, dy, range)
    local nearest, hit, normal
    local function try(b)
        local enter, leave, front = -math.huge, math.huge, false
        for _, a in ipairs({ { z, dz, b.near, b.far }, { y, dy, b.low, b.high } }) do
            local at, way, from, to = a[1], a[2], a[3], a[4]
            if math.abs(way) < 1e-6 then
                if at <= from or at >= to then return end
            else
                local one, two = (from - at) / way, (to - at) / way
                if math.min(one, two) > enter then enter, front = math.min(one, two), a[1] == z and way == dz end
                leave = math.min(leave, math.max(one, two))
            end
        end
        if enter > 0 and enter <= leave and enter <= range and enter < (nearest or math.huge) then
            nearest, hit, normal = enter, b, front and 0 or b.upright or 1
        end
    end
    try({ near = -1e9, far = 1e9, low = -1e9, high = 10, material = "default" })
    if W.ceiling then try({ near = -1e9, far = 1e9, low = 10 + W.ceiling, high = 1e9, material = "default" }) end
    for _, b in ipairs(W.blocks) do try(b) end
    return nearest, hit, normal
end
function ray_pick()
    local r = {}
    function r:set_flags(f) self.flags = f end
    function r:set_range(v) self.range = v end
    function r:set_position(v) self.y, self.z = v.y, v.z end
    function r:set_direction(v)
        assert(math.abs(v.x * v.x + v.y * v.y + v.z * v.z - 1) < 1e-4, "not a direction")
        self.dy, self.dz = v.y, v.z
    end
    function r:query()
        assert(self.flags == 2 and self.range > 0)
        W.rays = (W.rays or 0) + 1
        self.d, self.hit, self.up = cast(self.z, self.y, self.dz, self.dy, self.range)
        return self.d ~= nil
    end
    function r:get_distance() return self.d or 0 end
    function r:get_normal() return vec(0, self.up, math.sqrt(1 - self.up ^ 2)) end
    function r:get_result() return { material_name = "materials\\" .. (self.hit and self.hit.material or "default") } end
    return r
end
function system_ini()
    return {
        line_exist = function(_, section, key) return section == "actor" and W.ini[key] ~= nil end,
        r_string = function(_, _, key) return assert(W.ini[key], "FATAL: no line " .. key) end,
        r_float = function(_, _, key) return tonumber((assert(W.ini[key], "FATAL: no line " .. key))) end,
    }
end
function device()                                           -- the camera: it tilts by a quarter of the lean (cam_Update)
    local tilt, up = math.rad(W.lean / 4), W.pitch
    return { is_paused = W.stopped, cam_pos = vec(W.x, 10 + W.y + (W.eyes or 0), W.z), cam_dir = vec(0, math.sin(up), math.cos(up)),
        cam_right = vec(math.cos(tilt), math.sin(tilt) * math.cos(up), -math.sin(tilt) * math.sin(up)), width = W.width, height = W.height }
end
axr_main = { weapon_is_zoomed = false }
actor_menu = {
    set_msg = function(kind, text, seconds) assert(kind == 1 and seconds < 1) W.screen = text end,
    is_hud_free = function() return not W.menu end,
}
game = { translate_string = function(id) return W.strings[id] or id end }
function W.die()
    send("actor_on_before_death", 0, { ret_value = true })
    W.dead = true
end
db = { actor = {
    alive = function() return not W.dead end,
    position = function() return vec(W.x, 10 + W.y, W.z) end,
    get_actor_direction = function() return vec(0, -W.pitch, 0) end,    -- angles: to the right of z, and downward
    get_actor_walk_accel = function() return W.walk_accel end,
    set_actor_walk_accel = function(_, v) W.walk_accel = v end,
    get_actor_run_coef = function() return W.run end,
    get_actor_lookout_coef = function() return W.look end,
    set_actor_lookout_coef = function(_, v) W.look = v end,
    get_actor_jump_speed = function() return W.jump_speed end,
    set_actor_jump_speed = function(_, v) W.jump_speed = v end,
    set_actor_box_y_offset = function(_, n, offset) set_box(n, offset) end,
    get_attached_vehicle = function() return W.vehicle and {} or nil end,
} }

---------------------------------------------------------------- windows

-- The interface is 1024 by 768 on every screen. A window belongs to the one it is attached to, which
-- also takes it down. The game crashes if one that is still shown goes away while a level ends.
W.width, W.height, W.windows = 2560, 1440, {}
local function whole(v) return type(v) == "number" and v == math.floor(v) end
local Window = {}
Window.__index = Window
W.changes = 0                                               -- how often a script has changed a window
function Window:SetAutoDelete(b) self.auto = b end
function Window:SetWndPos(v) assert(v.vector2) self.x, self.y, W.changes = v.x, v.y, W.changes + 1 end
function Window:SetWndSize(v) assert(v.vector2) self.w, self.h, W.changes = v.x, v.y, W.changes + 1 end
function Window:Show(b) assert(type(b) == "boolean") self.shown, W.changes = b, W.changes + 1 end
function Window:Enable(b) self.enabled = b end
function Window:AttachChild(w)
    assert(w.auto and not w.parent, "nobody would take this window down")
    w.parent = self
    self.children[#self.children + 1] = w
end
local Picture = setmetatable({}, Window)
Picture.__index = Picture
function Picture:InitTexture(name) assert(W.textures[name], "no texture " .. name) self.texture = name end
function Picture:SetStretchTexture(b) self.stretch = b end
function Picture:SetTextureColor(c) self.color, W.changes = c, W.changes + 1 end
local Text = setmetatable({}, Window)
Text.__index = Text
function Text:SetFont(f) assert(f.line) self.font = f end
function Text:SetText(t) assert(type(t) == "string") self.text, W.changes = t, W.changes + 1 end
function Text:SetTextColor(c) self.color = c end
function Text:SetTextComplexMode(b) self.wraps = b end
function Text:SetTextAlignment(n) self.across = n end
function Text:SetVTextAlignment(n) self.down = n end
local function class(kind)
    return function() return setmetatable({ x = 0, y = 0, w = 0, h = 0, shown = true, enabled = true, children = {} }, kind) end
end
CUIScriptWnd, CUIStatic, CUITextWnd = class(Window), class(Picture), class(Text)
function vector2() return { vector2 = true, x = 0, y = 0, set = function(self, x, y) self.x, self.y = x, y return self end } end
function GetARGB(a, r, g, b)
    for _, v in ipairs({ a, r, g, b }) do assert(whole(v) and v >= 0 and v <= 255) end
    return string.format("%d,%d,%d,%d", a, r, g, b)
end
-- line height in the interface's units; the width of a letter is about half of that
function GetFontLetterica16Russian() return { line = 16 } end
function GetFontLetterica18Russian() return { line = 16.5 } end
function GetFontLetterica25() return { line = 26 } end
function get_hud()
    return {
        AddDialogToRender = function(_, w)
            for _, there in ipairs(W.windows) do assert(there ~= w) end
            w.shown = true
            W.windows[#W.windows + 1] = w
        end,
        RemoveDialogToRender = function(_, w)
            for i, there in ipairs(W.windows) do if there == w then w.shown = false table.remove(W.windows, i) return end end
        end,
    }
end
W.names = { [17] = "W", [31] = "S", [30] = "A", [32] = "D", [16] = "Q", [18] = "E", [29] = "Ctrl", [57] = "Space", [33] = "F", [200] = "Up" }
function dik_to_keyname(dik, here) assert(here == true) return W.names[dik] end
function W.look_at_screen()
    local seen = {}
    local function look(w, x, y)
        if not w.shown then return end
        x, y = x + w.x, y + w.y
        if w.texture or w.text then
            assert(w.w > 0 and w.h > 0 and (w.text or w.stretch), "nothing to see")
            seen[#seen + 1] = { x = x, y = y, w = w.w, h = w.h, texture = w.texture, text = w.text, color = w.color,
                line = w.font and w.font.line, across = w.across, down = w.down }
        end
        for _, c in ipairs(w.children) do look(c, x, y) end
    end
    for _, w in ipairs(W.windows) do look(w, 0, 0) end
    return seen
end

-- MCM: the options' defaults come from the scripts' own pages; W.options has what the player changed
W.defs = {}
ui_mcm = { get = function(path)
    assert(W.defs[path] ~= nil, "no such option: " .. path)
    local v = W.options[path]
    if v == nil then return W.defs[path] end
    return v
end, get_mod_key = function(n)                              -- 0: neither Shift nor Ctrl nor Alt is down
    local shift, ctrl, alt = key_state(42) == 1, key_state(29) == 1, key_state(56) == 1
    if n == 0 then return not (shift or ctrl or alt) end
    return ({ shift, ctrl, alt })[n] == true
end }

function W.load(name, source)
    local env = setmetatable({}, { __index = _G })
    _G[name] = env
    setfenv(assert(loadstring(source, name .. ".script")), env)()
    return env
end

function W.begin(names)
    for n = 0, 2 do set_box(n) end
    W.aabb = W.boxes[0]
    for _, name in ipairs(names) do
        local page, collection = nil, nil
        if _G[name].on_mcm_load then page, collection = _G[name].on_mcm_load() end
        for _, o in ipairs(page and page.gr or {}) do
            if o.def ~= nil then W.defs[collection .. "/" .. page.id .. "/" .. o.id] = o.def end
        end
    end
    for _, name in ipairs(names) do
        if _G[name].on_game_start then _G[name].on_game_start() end
    end
end
