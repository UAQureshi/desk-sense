#include <stdio.h>
#include <string.h>
#include <algorithm>
#include <math.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "driver/uart.h"
#include "esp_log.h"
#include "esp_timer.h"

static const char *TAG = "desk_sense";

constexpr gpio_num_t TRIG_PIN = GPIO_NUM_5;
constexpr gpio_num_t ECHO_PIN = GPIO_NUM_18;
constexpr uint32_t UART_BAUD = 115200;
constexpr uint64_t ECHO_TIMEOUT_US = 25000;
constexpr size_t SAMPLE_COUNT = 5;
constexpr float MIN_DISTANCE_CM = 20.0F;
constexpr float MAX_DISTANCE_CM = 150.0F;

static unsigned long sequence_number = 0;

static void init_uart() {
    uart_config_t uart_config = {
        .baud_rate = UART_BAUD,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };
    uart_driver_install(UART_NUM_0, 256, 0, 0, NULL, 0);
    uart_param_config(UART_NUM_0, &uart_config);
}

static void init_gpio() {
    gpio_config_t io_conf = {};
    io_conf.intr_type = GPIO_INTR_DISABLE;
    io_conf.mode = GPIO_MODE_OUTPUT;
    io_conf.pin_bit_mask = (1ULL << TRIG_PIN);
    io_conf.pull_down_en = GPIO_PULLDOWN_DISABLE;
    io_conf.pull_up_en = GPIO_PULLUP_DISABLE;
    gpio_config(&io_conf);
    gpio_set_level(TRIG_PIN, 0);

    io_conf.mode = GPIO_MODE_INPUT;
    io_conf.pin_bit_mask = (1ULL << ECHO_PIN);
    gpio_config(&io_conf);
}

static uint64_t measure_pulse_duration_us() {
    gpio_set_level(TRIG_PIN, 0);
    esp_rom_delay_us(2);
    gpio_set_level(TRIG_PIN, 1);
    esp_rom_delay_us(10);
    gpio_set_level(TRIG_PIN, 0);

    uint64_t start_time = esp_timer_get_time();
    uint64_t timeout_time = start_time + ECHO_TIMEOUT_US;

    while (gpio_get_level(ECHO_PIN) == 0) {
        if (esp_timer_get_time() > timeout_time) {
            return 0;
        }
    }

    start_time = esp_timer_get_time();

    while (gpio_get_level(ECHO_PIN) == 1) {
        if (esp_timer_get_time() > timeout_time) {
            return 0;
        }
    }

    uint64_t end_time = esp_timer_get_time();
    return end_time - start_time;
}

static float measure_distance_cm() {
    uint64_t duration_us = measure_pulse_duration_us();
    if (duration_us == 0) {
        return NAN;
    }

    float distance_cm = (duration_us * 0.0343F) / 2.0F;
    if (distance_cm < MIN_DISTANCE_CM || distance_cm > MAX_DISTANCE_CM) {
        return NAN;
    }
    return distance_cm;
}

static float compute_median(float *values, size_t count) {
    std::sort(values, values + count);
    if ((count % 2U) == 1U) {
        return values[count / 2U];
    }
    return (values[(count / 2U) - 1U] + values[count / 2U]) / 2.0F;
}

static bool collect_filtered_reading(float *last_reading, float *median_reading) {
    float samples[SAMPLE_COUNT];
    size_t valid_count = 0;
    *last_reading = NAN;
    *median_reading = NAN;

    for (size_t index = 0; index < SAMPLE_COUNT; ++index) {
        float reading = measure_distance_cm();
        if (!isnan(reading)) {
            samples[valid_count++] = reading;
            *last_reading = reading;
        }
        vTaskDelay(pdMS_TO_TICKS(35));
    }

    if (valid_count == 0) {
        return false;
    }

    *median_reading = compute_median(samples, valid_count);
    return true;
}

static void print_number_or_null(float value, uint8_t decimals) {
    if (isnan(value)) {
        printf("null");
    } else {
        printf("%.*f", decimals, value);
    }
}

extern "C" void app_main() {
    init_uart();
    init_gpio();

    ESP_LOGI(TAG, "Desk Sense sensor initialized");

    while (1) {
        float last_reading = NAN;
        float median_reading = NAN;
        bool valid = collect_filtered_reading(&last_reading, &median_reading);

        printf("{\"seq\":%lu,\"t_ms\":%llu,\"distance_cm\":",
               sequence_number++,
               (unsigned long long)esp_timer_get_time() / 1000ULL);
        print_number_or_null(last_reading, 2);
        printf(",\"median_cm\":");
        print_number_or_null(median_reading, 2);
        printf(",\"valid\":%s}\n", valid ? "true" : "false");

        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
