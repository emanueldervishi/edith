"""Circuit blocks loaded by build_design.py --rev-c."""

def connector(ref, value, pins, x, y):
    size = len(pins)
    component('Connector_Generic', f'Conn_01x{size:02}', ref, value, x, y,
              {str(i): n for i, n in enumerate(pins, 1) if n},
              f'Connector_JST:JST_SH_SM{size:02}B-SRSS-TB_1x{size:02}-1MP_P1.00mm_Horizontal')


def button(ref, value, signal, x, y):
    component('Switch', 'SW_Push', ref, value, x, y, {'1': signal, '2': 'GND'},
              'Button_Switch_SMD:SW_SPST_TL3342')


addtext('1S BATTERY / CHARGER / REGULATED POWER', 395, 18, 2.5)
connector('J100', 'Regulated 5 V input, 500 mA minimum', ['+5V_IN', 'GND'], 435, 43)
connector('J103', 'Protected 4.2 V Li-ion pack with 10k NTC', ['VBAT', 'GND', 'BAT_NTC'], 555, 43)
component('Device', 'Fuse', 'F100', '750mA input fuse', 484, 43,
          {'1': '+5V_IN', '2': 'CHG_IN'}, 'Fuse:Fuse_0603_1608Metric')
component('Battery_Management', 'BQ24074RGT', 'U104', 'BQ24074RGTR', 485, 96, {
    '1': 'BAT_NTC', '2': 'VBAT', '3': 'VBAT', '4': 'GND', '5': 'GND',
    '6': 'CHG_IN', '8': 'GND', '10': 'SYS_RAW', '11': 'SYS_RAW',
    '12': 'CHG_ILIM', '13': 'CHG_IN', '16': 'CHG_ISET', '17': 'GND',
})
res('R130', '4.42k / ~201mA', 'CHG_ISET', 'GND', 565, 90)
res('R131', '3.09k', 'CHG_ILIM', 'GND', 602, 90)
for ref, net, x in [('C130', 'CHG_IN', 395), ('C131', 'VBAT', 425), ('C132', 'SYS_RAW', 565)]:
    cap(ref, '10uF / 10V', net, 'GND', x, 135, '0805_2012')
component('Switch', 'SW_SPDT', 'SW100', 'Power enable', 625, 43,
          {'1': 'GND', '2': 'SYS_ENABLE', '3': 'SYS_RAW'}, 'Button_Switch_SMD:SW_SPDT_PCM12')
addtext('USB500 input strap. Charge only a protected 4.2 V 1S pack rated for 200 mA or more.\nPack must supply its own cell over/under-voltage and overcurrent protection.\nBattery runtime and charge temperature limits require the exact pack.', 395, 156)
for index, (ref, part, rail, x) in enumerate([
        ('U100', 'TPS63001', '+3V3', 705), ('U105', 'TPS63002', '+5V_SYS', 895)]):
    lhs, rhs = f'{ref}_L1', f'{ref}_L2'
    component('Regulator_Switching', part, ref, part+'DRCR', x, 85, {
        '1': rail, '2': rhs, '3': 'GND', '4': lhs, '5': 'SYS_RAW', '6': 'SYS_ENABLE',
        '7': 'GND', '8': 'SYS_RAW', '9': 'GND', '10': rail, '11': 'GND',
    })
    component('Device', 'L', f'L{100+index}', '2.2uH / check Isat', x+50, 85,
              {'1': lhs, '2': rhs}, 'Inductor_SMD:L_Wuerth_MAPI-4020')
    for offset, (value, net) in enumerate([
            ('10uF / 10V', 'SYS_RAW'), ('22uF / 10V', rail), ('22uF / 10V', rail)]):
        cap(f'C{140+3*index+offset}', value, net, 'GND', x-30+30*offset, 133, '0805_2012')
component('Device', 'Fuse', 'F101', '100mA HDMI source fuse', 960, 133,
          {'1': '+5V_SYS', '2': '+5V_HDMI'}, 'Fuse:Fuse_0603_1608Metric')
cap('C104', '100nF / 16V', '+5V_HDMI', 'GND', 1005, 133)
addtext('5 V converter supplies HDMI source signalling. Driver supply still needs measurement.', 665, 156)

esp_gpio = {
    0: 'WIFI_BOOT', 1: 'WIFI_RTS', 2: 'WIFI_CTS',
    10: 'CAM_XCLK_3V3', 11: 'CAM_Y8', 12: 'CAM_Y7', 13: 'CAM_PCLK',
    14: 'CAM_Y6', 15: 'CAM_Y2', 16: 'CAM_Y5', 17: 'CAM_Y3', 18: 'CAM_Y4',
    33: 'WIFI_RX', 34: 'WIFI_TX', 38: 'CAM_VSYNC', 39: 'CAM_SCL',
    40: 'CAM_SDA', 43: 'ESP_PROG_TX', 44: 'ESP_PROG_RX',
    47: 'CAM_HREF', 48: 'CAM_Y9',
}
# ESP32-S3-MINI-1U datasheet Table 3-1. IO26 belongs to PSRAM on N4R2.
esp_pads = {**{i: i+4 for i in range(22)}, 26: 26, 47: 27, 33: 28,
            34: 29, 48: 30, **{i: i-4 for i in range(35, 43)},
            43: 39, 44: 40, 45: 41, 46: 44}
wifi = {str(esp_pads[gpio]): net for gpio, net in esp_gpio.items()}
wifi.update({str(pin): 'GND' for pin in (1, 2, 42, 43, *range(46, 66))})
wifi.update({'3': '+3V3', '45': 'WIFI_EN'})
esp = component('RF_Module', 'ESP32-S3-MINI-1U', 'U101',
                'ESP32-S3-MINI-1U-N4R2', 487, 262, wifi)
for pin in walkpins(esp):
    name = key(pin, 'name')[1]
    if name.startswith('IO'):
        assert esp_pads[int(name[2:])] == int(key(pin, 'number')[1]), name
(R/'esp32-gpio-map.json').write_text(json.dumps(esp_gpio, indent=2)+'\n')
res('R100', '10k', '+3V3', 'WIFI_EN', 565, 217)
res('R101', '10k', '+3V3', 'WIFI_BOOT', 605, 217)
cap('C105', '1uF', 'WIFI_EN', 'GND', 565, 253)
cap('C106', '22uF', '+3V3', 'GND', 605, 253, '0805_2012')
cap('C107', '100nF', '+3V3', 'GND', 645, 253)
for i, net in enumerate(['ESP_PROG_RX', 'ESP_PROG_TX', 'WIFI_BOOT', 'WIFI_EN', 'GND']):
    tp('TP'+str(100+i), net, 410+i*45, 329)
addtext('ESP32-S3 / EXTERNAL 2.4 GHz ANTENNA', 395, 187, 2.5)
addtext('UART with RTS/CTS to RP2350. ROM loader uses GPIO43/44.\nHold GPIO0 low through EN reset to enter download mode.', 395, 347)

camera = {
    2:'GND', 3:'CAM_SDA', 4:'CAM_AVDD', 5:'CAM_SCL', 6:'CAM_RESET',
    7:'CAM_VSYNC', 8:'CAM_PWDN', 9:'CAM_HREF', 10:'CAM_DVDD', 11:'CAM_IOVDD',
    12:'CAM_Y9', 13:'CAM_XCLK', 14:'CAM_Y8', 15:'GND', 16:'CAM_Y7',
    17:'CAM_PCLK', 18:'CAM_Y6', 19:'CAM_Y2', 20:'CAM_Y5', 21:'CAM_Y3',
    22:'CAM_Y4', 23:'GND', 24:'CAM_AF', 25:'GND', 26:'GND',
}
component('Connector_Generic', 'Conn_01x26', 'J101',
          'AFC01-S24FCC-00 / Seeed OV5640 114993115', 751, 256,
          {str(pin): net for pin, net in camera.items()}, 'Edith:FPC-SMD_P0.5-24P_FGS-XJ-H2.0')
addtext('OV5640 DVP / SEEED 114993115', 685, 187, 2.5)
addtext('JA1 pinout and camera voltage domains follow Seeed Sense expansion board.\nConfirm AF current, thresholds and startup with the exact module.', 685, 306)
for i, (name, rail) in enumerate([('SGM2036-2.8YUDH4G/TR', 'CAM_IOVDD'),
                                  ('SGM2036-1.3YUDH4G/TR', 'CAM_DVDD')]):
    x = 843+i*94
    component('Connector_Generic', 'Conn_01x05', f'U{106+i}', name, x, 220,
              {'1': rail, '2': 'GND', '3': '+3V3', '4': '+3V3', '5': 'GND'},
              'Edith:UTDFN-4_L1.0-W1.0-P0.63-BL-EP')
    cap(f'C{150+i}', '4.7uF', '+3V3', 'GND', x+27, 219, '0603_1608')
    cap(f'C{152+i}', '2.2uF', rail, 'GND', x+27, 247, '0603_1608')
component('Device', 'FerriteBead', 'FB100', '120R @ 100MHz', 835, 277,
          {'1':'CAM_IOVDD','2':'CAM_AVDD'}, 'Inductor_SMD:L_0603_1608Metric')
cap('C154','2.2uF','CAM_AVDD','GND', 867, 278, '0603_1608')
component('Device', 'D_Schottky', 'D100', 'BAT54WS', 940, 278,
          {'1':'CAM_AF','2':'CAM_IOVDD'}, 'Diode_SMD:D_SOD-323')
cap('C155','2.2uF','CAM_AF','GND', 978, 278, '0603_1608')
for ref, net, rail, x in [('R104','CAM_SDA','CAM_IOVDD',690),
                          ('R105','CAM_SCL','CAM_IOVDD',730),
                          ('R106','CAM_RESET','CAM_IOVDD',770),
                          ('R132','CAM_PWDN','GND',810)]:
    res(ref, '10k' if ref in ('R106','R132') else '4.7k', rail, net, x, 335)
component('74xGxx', 'SN74LVC1G125DBV', 'U108', 'SN74LVC1G125DBVR', 876, 335,
          {'1':'GND','2':'CAM_XCLK_3V3','3':'GND','4':'CAM_XCLK','5':'CAM_IOVDD'})
cap('C156','100nF','CAM_IOVDD','GND', 930, 335)
cap('C157','100nF','CAM_RESET','GND', 970, 335)

addtext('AUDIO / IMU / USER BUTTON', 620, 373, 2.5)
component('Sensor_Audio', 'ICS-43434', 'MIC100', 'ICS-43434', 664, 415,
          {'1':'I2S_WS','2':'GND','3':'GND','4':'I2S_BCLK','5':'+3V3','6':'I2S_MIC'})
amp_symbol=library('Audio','MAX98357A')
for pin in walkpins(amp_symbol):
    if key(pin,'number')[1]=='17':
        pin[1]=S('passive')  # Exposed pad is connected to ground per the datasheet.
component('Audio','MAX98357A','U109','MAX98357AETE+', 760, 415,
          {'1':'I2S_SPK','3':'GND','4':'AMP_SD','7':'SYS_RAW','8':'SYS_RAW',
           '9':'SPK_P','10':'SPK_N','11':'GND','14':'I2S_WS','15':'GND',
           '16':'I2S_BCLK','17':'GND'})
connector('J104','8-ohm floating speaker', ['SPK_P','SPK_N'], 843, 408)
res('R133','0R','AMP_EN','AMP_SD', 828, 436)
res('R134','100k','AMP_SD','GND', 861, 436)
cap('C158','100nF','+3V3','GND', 645, 467)
cap('C159','10uF','SYS_RAW','GND', 725, 467,'0805_2012')
cap('C160','100nF','SYS_RAW','GND', 763, 467)
component('Sensor_Motion','LSM6DS3','U110','LSM6DS3TR-C', 970, 418, {
    '1':'IMU_ADDR','2':'IMU_SDX','3':'GND','4':'IMU_INT','5':'+3V3','6':'GND',
    '7':'GND','8':'+3V3','12':'+3V3','13':'IMU_SCL','14':'IMU_SDA',
})
res('R135','4.7k','+3V3','IMU_SDA', 938, 468)
res('R136','4.7k','+3V3','IMU_SCL', 976, 468)
cap('C161','100nF','+3V3','GND', 1015, 468)
cap('C162','100nF','+3V3','GND', 1055, 468)
res('R138','0R','IMU_ADDR','GND',1010,510)
res('R139','0R','IMU_SDX','GND',1060,510)
button('SW101','User button','USER_KEY', 670, 510)
res('R137','10k','+3V3','USER_KEY', 715, 510)
for index, net in enumerate(['+5V_IN','CHG_IN','CAM_IOVDD','CAM_DVDD','CAM_AVDD','CAM_AF']):
    component('power','PWR_FLAG',f'#FLG{110+index}','PWR_FLAG', 750+index*48, 520, {'1':net}, '')
