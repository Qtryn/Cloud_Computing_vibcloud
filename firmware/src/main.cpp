#include <Arduino.h>
#include <Wire.h>
#include <esp_timer.h>
#include <freertos/queue.h>
#include <freertos/task.h>

#if __has_include("local_config.h")
#include "local_config.h"
#endif

#if defined(VIBCLOUD_DIAGNOSTICS) && defined(VIBCLOUD_WIFI_SSID)
#include <WiFi.h>
#endif

#ifndef VIBCLOUD_I2C_SDA
#define VIBCLOUD_I2C_SDA SDA
#endif
#ifndef VIBCLOUD_I2C_SCL
#define VIBCLOUD_I2C_SCL SCL
#endif
#ifndef VIBCLOUD_MPU_ADDRESS
#define VIBCLOUD_MPU_ADDRESS 0x68
#endif

namespace {
constexpr int kSamples = 500;
constexpr uint32_t kPeriodUs = 2000;
constexpr uint32_t kI2cHz = 400000;
constexpr float kCountsPerG = 8192.0f;
constexpr uint8_t kAddress = VIBCLOUD_MPU_ADDRESS;

struct CaptureWindow {
    int16_t acceleration[kSamples][3];
    uint32_t timestamp[kSamples];
    uint32_t sequence;
    uint32_t errors;
    uint32_t missedTicks;
    uint32_t droppedWindows;
    bool stream;
};

CaptureWindow windows[3];
QueueHandle_t freeWindows;
QueueHandle_t readyWindows;
QueueHandle_t commands;
TaskHandle_t sampler;
esp_timer_handle_t sampleTimer;
bool sensorReady;

bool writeRegister(uint8_t reg, uint8_t value) {
    Wire.beginTransmission(kAddress);
    Wire.write(reg);
    Wire.write(value);
    return Wire.endTransmission() == 0;
}

bool readRegisters(uint8_t reg, uint8_t* data, uint8_t count) {
    Wire.beginTransmission(kAddress);
    Wire.write(reg);
    if (Wire.endTransmission(false) != 0 || Wire.requestFrom(kAddress, count) != count) {
        return false;
    }
    for (uint8_t i = 0; i < count; ++i) {
        data[i] = Wire.read();
    }
    return true;
}

bool readAcceleration(int16_t xyz[3]) {
    uint8_t bytes[6];
    if (!readRegisters(0x3b, bytes, sizeof(bytes))) {
        return false;
    }
    for (int axis = 0; axis < 3; ++axis) {
        xyz[axis] = static_cast<int16_t>((bytes[2 * axis] << 8) | bytes[2 * axis + 1]);
    }
    return true;
}

void tick(void*) {
    xTaskNotifyGive(sampler);
}

void sample(void*) {
    for (;;) {
        char command;
        xQueueReceive(commands, &command, portMAX_DELAY);
        if (command != 'g' && command != 'c') {
            continue;
        }

        const bool stream = command == 'c';
        uint32_t sequence = 0;
        uint32_t droppedWindows = 0;
        ulTaskNotifyTake(pdTRUE, 0);
        if (esp_timer_start_periodic(sampleTimer, kPeriodUs) != ESP_OK) {
            continue;
        }
        bool stop = false;
        do {
            ++sequence;
            CaptureWindow* window = nullptr;
            if (xQueueReceive(freeWindows, &window, 0) != pdTRUE) {
                ++droppedWindows;
            } else {
                window->sequence = sequence;
                window->errors = 0;
                window->missedTicks = 0;
                window->droppedWindows = droppedWindows;
                window->stream = stream;
            }

            uint32_t start = 0;
            for (int i = 0; i < kSamples; ++i) {
                const uint32_t pending = ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(100));
                if (xQueueReceive(commands, &command, 0) == pdTRUE && command == 's') {
                    stop = true;
                    break;
                }
                if (!window) {
                    continue;
                }
                const uint32_t now = micros();
                if (i == 0) {
                    start = now;
                }
                window->timestamp[i] = now - start;
                window->missedTicks += pending > 0 ? pending - 1 : 1;
                int16_t* xyz = window->acceleration[i];
                if (!readAcceleration(xyz)) {
                    xyz[0] = xyz[1] = xyz[2] = 0;
                    ++window->errors;
                }
            }

            if (window) {
                if (stop) {
                    xQueueSend(freeWindows, &window, 0);
                } else {
                    xQueueSend(readyWindows, &window, 0);
                }
            }
        } while (stream && !stop);
        esp_timer_stop(sampleTimer);
    }
}

void printWindow(const CaptureWindow& window) {
    uint32_t minInterval = UINT32_MAX;
    uint32_t maxInterval = 0;
    for (int i = 1; i < kSamples; ++i) {
        const uint32_t interval = window.timestamp[i] - window.timestamp[i - 1];
        minInterval = min(minInterval, interval);
        maxInterval = max(maxInterval, interval);
    }
    const double rate = window.timestamp[kSamples - 1] ?
        1000000.0 * (kSamples - 1) / window.timestamp[kSamples - 1] : 0.0;
    Serial.printf("# STATS seq=%u hz=%.2f min_us=%u max_us=%u errors=%u missed=%u dropped=%u\n",
                  window.sequence, rate, minInterval, maxInterval, window.errors,
                  window.missedTicks, window.droppedWindows);
    if (window.stream) {
        Serial.printf("# BEGIN errors=%u seq=%u missed=%u dropped=%u\n", window.errors,
                      window.sequence, window.missedTicks, window.droppedWindows);
    } else {
        Serial.printf("# BEGIN errors=%u\n", window.errors);
    }
    for (int i = 0; i < kSamples; ++i) {
        const int16_t* xyz = window.acceleration[i];
        Serial.printf("%u,%.7f,%.7f,%.7f\n", window.timestamp[i], xyz[0] / kCountsPerG,
                      xyz[1] / kCountsPerG, xyz[2] / kCountsPerG);
    }
    Serial.println("# END");
}

void printDiagnostics() {
    Serial.printf("# DEVICE chip=%s revision=%u cpu_mhz=%u flash_bytes=%u psram_found=%u psram_bytes=%u free_heap=%u\n",
                  ESP.getChipModel(), ESP.getChipRevision(), ESP.getCpuFreqMHz(), ESP.getFlashChipSize(),
                  psramFound(), ESP.getPsramSize(), ESP.getFreeHeap());
    Serial.printf("# SENSOR sda=%d scl=%d i2c_hz=%u address=0x%02x nominal_hz=500 range_g=4 ready=%d\n",
                  VIBCLOUD_I2C_SDA, VIBCLOUD_I2C_SCL, kI2cHz, kAddress, sensorReady);
}

#if defined(VIBCLOUD_DIAGNOSTICS)
void scanBus() {
    unsigned found = 0;
    for (uint8_t address = 8; address < 120; ++address) {
        Wire.beginTransmission(address);
        if (Wire.endTransmission() == 0) {
            Serial.printf("# I2C found=0x%02x\n", address);
            ++found;
        }
    }
    Serial.printf("# I2C count=%u\n", found);
}

void checkWifi() {
#if defined(VIBCLOUD_WIFI_SSID)
    WiFi.mode(WIFI_STA);
    WiFi.begin(VIBCLOUD_WIFI_SSID, VIBCLOUD_WIFI_PASSWORD);
    const uint32_t start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < 10000) {
        delay(100);
    }
    Serial.println(WiFi.status() == WL_CONNECTED ? "# WIFI connected" : "# WIFI timed_out");
    WiFi.mode(WIFI_OFF);
#else
    Serial.println("# WIFI skipped (no local configuration)");
#endif
}
#endif
}  // namespace

void setup() {
    Serial.begin(921600);
#if defined(VIBCLOUD_DIAGNOSTICS)
    const uint32_t start = millis();
    while (!Serial && millis() - start < 3000) {
        delay(10);
    }
#endif
    const bool busReady = Wire.begin(VIBCLOUD_I2C_SDA, VIBCLOUD_I2C_SCL, kI2cHz);
    Wire.setTimeOut(3);
    uint8_t identity = 0;
    const bool identified = busReady && readRegisters(0x75, &identity, 1);
    sensorReady = identified && identity == 0x68 && writeRegister(0x6b, 0x01) &&
                  writeRegister(0x1a, 0x01) && writeRegister(0x19, 0x01) && writeRegister(0x1c, 0x08);
    printDiagnostics();
#if defined(VIBCLOUD_DIAGNOSTICS)
    if (busReady) {
        scanBus();
    }
    Serial.printf("# MPU6050 who_am_i=0x%02x read_ok=%d\n", identity, identified);
    checkWifi();
#endif
    if (!sensorReady) {
        Serial.println("# ERROR sensor initialization failed");
        return;
    }

    freeWindows = xQueueCreate(3, sizeof(CaptureWindow*));
    readyWindows = xQueueCreate(3, sizeof(CaptureWindow*));
    commands = xQueueCreate(4, sizeof(char));
    esp_timer_create_args_t timerArgs{};
    timerArgs.callback = tick;
    timerArgs.name = "vib-sample";
    if (!freeWindows || !readyWindows || !commands || esp_timer_create(&timerArgs, &sampleTimer) != ESP_OK ||
        xTaskCreate(sample, "vib-sampling", 4096, nullptr, 3, &sampler) != pdPASS) {
        sensorReady = false;
        Serial.println("# ERROR capture task initialization failed");
        return;
    }
    for (auto& window : windows) {
        CaptureWindow* pointer = &window;
        xQueueSend(freeWindows, &pointer, 0);
    }
    delay(100);
    Serial.println("# READY g=one window c=continuous s=stop i=device information");
}

void loop() {
    if (Serial.available()) {
        const char command = Serial.read();
        if (command == 'i') {
            printDiagnostics();
        } else if (command == 'g' || command == 'c' || command == 's') {
            if (!sensorReady || xQueueSend(commands, &command, 0) != pdTRUE) {
                Serial.println("# ERROR capture unavailable");
            }
        }
    }
    CaptureWindow* window;
    if (sensorReady && xQueueReceive(readyWindows, &window, 0) == pdTRUE) {
        printWindow(*window);
        xQueueSend(freeWindows, &window, 0);
    } else {
        delay(1);
    }
}
