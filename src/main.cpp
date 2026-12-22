#include <Arduino.h>
#include <Servo.h>

// Head servo on the shield's SERVO_1 header (SERVO_2 would be pin 9)
const uint8_t SERVO_PIN = 10;
Servo servo;

// L293D motor shield (Adafruit v1 clone) shift register pins
const uint8_t LATCH_PIN  = 12;
const uint8_t CLOCK_PIN  = 4;
const uint8_t ENABLE_PIN = 7;   // 74HC595 output enable, active LOW
const uint8_t DATA_PIN   = 8;

// Direction bits for all motors live in one shift register byte
uint8_t latchState = 0;

void writeLatch() {
  digitalWrite(LATCH_PIN, LOW);
  shiftOut(DATA_PIN, CLOCK_PIN, MSBFIRST, latchState);
  digitalWrite(LATCH_PIN, HIGH);
}

void shieldBegin() {
  pinMode(LATCH_PIN, OUTPUT);
  pinMode(CLOCK_PIN, OUTPUT);
  pinMode(DATA_PIN, OUTPUT);
  pinMode(ENABLE_PIN, OUTPUT);
  latchState = 0;
  writeLatch();
  digitalWrite(ENABLE_PIN, LOW);  // enable shift register outputs
}

struct Motor {
  uint8_t pwmPin;   // speed pin
  uint8_t bitA;     // shift register bit for forward
  uint8_t bitB;     // shift register bit for backward
  bool reversed;    // flip direction if the motor is wired/mounted backwards

  void begin() {
    pinMode(pwmPin, OUTPUT);
    setSpeed(0);
  }

  // speed: -100 (full backward) to +100 (full forward), 0 = stop
  void setSpeed(int speed) {
    speed = constrain(speed, -100, 100);
    if (reversed) speed = -speed;

    latchState &= ~((1 << bitA) | (1 << bitB));
    if (speed > 0) latchState |= (1 << bitA);
    else if (speed < 0) latchState |= (1 << bitB);
    writeLatch();

    analogWrite(pwmPin, map(abs(speed), 0, 100, 0, 255));
  }
};

// Shield port pins:  M1 = {11, 2, 3}, M2 = {3, 1, 4}, M3 = {6, 5, 7}, M4 = {5, 0, 6}
//                  {pwm, A, B, reversed}
Motor front_left  = {11, 2, 3, true};  // M1
Motor front_right = { 3, 1, 4, true};  // M2
Motor back_right  = { 6, 5, 7, true};  // M3
Motor back_left   = { 5, 0, 6, true};  // M4

// ---------------------------------------------------------------------------
// FlySky iBus receiver on Serial1 (receiver iBus signal -> D0 / RX)
//
// Packet: 32 bytes every ~7 ms
//   [0] 0x20 (length)  [1] 0x40 (command)
//   [2..29] 14 channels, 2 bytes each, little-endian, 1000..2000
//   [30..31] checksum = 0xFFFF - sum of bytes 0..29, little-endian
// ---------------------------------------------------------------------------
const uint8_t IBUS_CHANNELS = 14;
uint16_t ibusChannels[IBUS_CHANNELS];
unsigned long lastIbusPacket = 0;

// Feed incoming bytes through a small state machine. Returns true when a
// complete, valid packet has updated ibusChannels.
bool readIbus() {
  static uint8_t buf[32];
  static uint8_t pos = 0;
  bool updated = false;

  while (Serial1.available()) {
    uint8_t b = Serial1.read();

    // Resync on the two header bytes
    if (pos == 0 && b != 0x20) continue;
    if (pos == 1 && b != 0x40) { pos = 0; continue; }

    buf[pos++] = b;
    if (pos < 32) continue;
    pos = 0;

    uint16_t sum = 0xFFFF;
    for (uint8_t i = 0; i < 30; i++) sum -= buf[i];
    uint16_t checksum = buf[30] | (buf[31] << 8);
    if (sum != checksum) continue;  // corrupted packet, drop it

    for (uint8_t i = 0; i < IBUS_CHANNELS; i++) {
      ibusChannels[i] = buf[2 + i * 2] | (buf[3 + i * 2] << 8);
    }
    lastIbusPacket = millis();
    updated = true;
  }
  return updated;
}

// Channel (1-based, as labelled on the transmitter) scaled to -100..+100
int channelPercent(uint8_t ch) {
  int value = constrain((int)ibusChannels[ch - 1], 1000, 2000);
  int percent = (value - 1500) / 5;
  if (abs(percent) < 5) percent = 0;  // deadband so the droid sits still at centre
  return percent;
}

// ---------------------------------------------------------------------------
// Control mapping (FlySky mode 2 defaults)
//   CH1 = right stick left/right  -> strafe left/right
//   CH2 = right stick up/down     -> forward/backward
//   CH4 = left stick left/right   -> rotate on the spot
// ---------------------------------------------------------------------------
const uint8_t CH_STRAFE  = 1;
const uint8_t CH_FORWARD = 2;
const uint8_t CH_ROTATE  = 4;

const unsigned long FAILSAFE_MS = 250;  // stop if no packets for this long

// Strafe yaw correction for an off-centre centre of gravity.
// Strafing on its own should move the droid straight sideways. If instead it
// turns while strafing right, adjust this in small steps (0.05):
//   turns clockwise      -> make it more negative
//   turns anticlockwise  -> make it more positive
// Strafing left is corrected automatically by the same value.
const float STRAFE_ROTATE_TRIM = 0.0;

// Flip if the droid slides the opposite way to the stick. Needed when the
// mecanum wheels' roller pattern is the mirror of what the mixing assumes.
const bool STRAFE_REVERSED = true;

// Flip if the droid rotates the opposite way to the left stick.
// Correct: stick left -> left wheels backward, right wheels forward.
const bool ROTATE_REVERSED = false;

// Mecanum mixing. All inputs -100..+100.
//   forward: + = forwards     strafe: + = right     rotate: + = clockwise
void mecanumDrive(int forward, int strafe, int rotate) {
  rotate += (int)(strafe * STRAFE_ROTATE_TRIM);
  int s = STRAFE_REVERSED ? -strafe : strafe;
  if (ROTATE_REVERSED) rotate = -rotate;

  int fl = forward + s + rotate;
  int fr = forward - s - rotate;
  int bl = forward - s + rotate;
  int br = forward + s - rotate;

  // If any wheel exceeds 100, scale all four down together so the
  // direction of travel stays correct (clipping would distort it)
  int biggest = max(max(abs(fl), abs(fr)), max(abs(bl), abs(br)));
  if (biggest > 100) {
    fl = fl * 100 / biggest;
    fr = fr * 100 / biggest;
    bl = bl * 100 / biggest;
    br = br * 100 / biggest;
  }

  front_left.setSpeed(fl);
  front_right.setSpeed(fr);
  back_left.setSpeed(bl);
  back_right.setSpeed(br);
}

void stopAll() {
  mecanumDrive(0, 0, 0);
}

// ---------------------------------------------------------------------------
// Head servo: looks in the direction the droid is travelling.
//   forward / no input -> centre   strafe right -> right   strafe left -> left
//   diagonals -> in between        backwards -> centre (it can't look behind)
// ---------------------------------------------------------------------------
const int HEAD_CENTRE    = 90;     // servo angle when looking straight ahead
const int HEAD_MAX_TURN  = 90;     // furthest the head turns either side, degrees
const bool HEAD_REVERSED = true;   // set true if the head looks the wrong way
const int HEAD_STEP      = 10;     // max degrees per update, for smooth turning
const unsigned long HEAD_UPDATE_MS = 20;

int headTarget = 0;     // -HEAD_MAX_TURN (left) .. +HEAD_MAX_TURN (right)
int headPosition = 0;

void aimHead(int forward, int strafe) {
  if (strafe == 0) {
    headTarget = 0;
    return;
  }
  // Angle of travel: 0 = straight ahead, +90 = right, -90 = left.
  // Using abs(forward) means reversing diagonally still looks to that side.
  float angle = atan2((float)strafe, (float)abs(forward)) * 180.0 / PI;
  headTarget = constrain((int)angle, -HEAD_MAX_TURN, HEAD_MAX_TURN);
}

void writeHead() {
  int turn = HEAD_REVERSED ? headPosition : -headPosition;
  servo.write(HEAD_CENTRE + turn);
}

// Move the head towards its target a little at a time
void updateHead() {
  static unsigned long lastUpdate = 0;
  if (millis() - lastUpdate < HEAD_UPDATE_MS) return;
  lastUpdate = millis();

  if (headPosition == headTarget) return;
  int step = constrain(headTarget - headPosition, -HEAD_STEP, HEAD_STEP);
  headPosition += step;
  writeHead();
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(115200);  // iBus

  shieldBegin();
  front_left.begin();
  front_right.begin();
  back_left.begin();
  back_right.begin();

  servo.attach(SERVO_PIN);
  writeHead();  // start looking straight ahead
}

void loop() {
  updateHead();

  if (readIbus()) {
    int forward = channelPercent(CH_FORWARD);
    int strafe  = channelPercent(CH_STRAFE);
    int rotate  = channelPercent(CH_ROTATE);
    mecanumDrive(forward, strafe, rotate);
    aimHead(forward, strafe);

    // Print a few times a second for debugging
    static unsigned long lastPrint = 0;
    if (millis() - lastPrint > 200) {
      lastPrint = millis();
      Serial.print("forward "); Serial.print(forward);
      Serial.print("  strafe "); Serial.print(strafe);
      Serial.print("  rotate "); Serial.println(rotate);
    }
  }

  // Failsafe: no signal (receiver unplugged, transmitter off) -> stop
  static bool failsafe = true;
  bool lost = millis() - lastIbusPacket > FAILSAFE_MS;
  if (lost && !failsafe) {
    stopAll();
    headTarget = 0;  // look forward
    Serial.println("No iBus signal - motors stopped");
  }
  failsafe = lost;
}
