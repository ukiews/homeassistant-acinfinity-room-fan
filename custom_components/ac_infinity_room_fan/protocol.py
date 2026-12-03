"""AC-TWT6 mode IDs and accepted parameter sets.

Adapted from dalinicus/homeassistant-acinfinity PR #169 (MIT).
"""

MODE_ACTIONS = {1: "[16]", 2: "[16,19]", 3: "[16,21]", 4: "[16,20]"}

MODE_FIELDS = frozenset(
    """
    abnormalState acitveTimerOff acitveTimerOn activeCycleOff activeCycleOn activeHh activeHt
    activeHtVpd activeHtVpdNums activeLh activeLt activeLtVpd activeLtVpdNums atType
    backlightSwitch co2Accuracy co2FanAccuracy co2FanHighSwitch co2FanHighValue
    co2FanLowSwitch co2FanLowValue co2FanSettingMode co2FanTargetSwitch co2FanTargetValue
    co2HighSwitch co2HighValue co2LowSwitch co2LowValue co2SettingMode co2TargetSwitch
    co2TargetValue devCompany devHh devHt devHtf devId devLh devLight devLt devLtf deviceColor
    ecOrTds ecTdsAccuracy ecTdsHighSwitch ecTdsHighValueEcMs ecTdsHighValueEcUs
    ecTdsHighValueTdsPpm ecTdsHighValueTdsPpt ecTdsLowSwitchEc ecTdsLowSwitchTds
    ecTdsLowValueEcMs ecTdsLowValueEcUs ecTdsLowValueTdsPpm ecTdsLowValueTdsPpt
    ecTdsSettingMode ecTdsTargetSwitch ecTdsTargetValueEcMs ecTdsTargetValueEcUs
    ecTdsTargetValueTdsPpm ecTdsTargetValueTdsPpt ecUnit externalPort hOsc hTrend
    hasBacklightSwitch hasKeytoneSwitch humidity insidePort insideTemp insideTrend insideType
    isAdvTempTrigger isOnMinMaxTime isOpenAutomation isOpenDoseTime isUpdateVpdNums
    keytoneSwitch lkType loadState loadType masterPort modeType moistureAccuracy
    moistureHighSwitch moistureHighValue moistureLowSwitch moistureLowValue
    moistureSettingMode moistureTargetSwitch moistureTargetValue offDoseTime offSpead
    onDoseTime onMaxTime onMinTime onSelfSpead onSpead onTime onTimeSwitch onlyUpdateSpeed
    otaUpdating outsidePort outsideTemp outsideTrend outsideType phAccuracy phHighSwitch
    phHighValue phLowSwitch phLowValue phSettingMode phTargetSwitch phTargetValue
    photocellSwitch port power powerState restore schedEndtTime schedStartTime secFucDevEffect
    secFucDevtype secFucParamNums secFucStatus sensorOneType sensorTwoType settingMode speak
    standardMode subDeviceId subDeviceType supportOta surplus tTrend targetHumi
    targetHumiSwitch targetTSwitch targetTemp targetTempF targetVpd targetVpdSwitch tdsUnit
    temperature temperatureF toward trend unit vOsc vpdSettingMode vpdnums vpdstatus
    waterLevelAccuracy waterLevelHighSwitch waterLevelHighValue waterLevelLowSwitch
    waterLevelLowValue waterLevelSettingMode waterLevelTargetSwitch waterLevelTargetValue
    waterTempAccuracy waterTempHighSwitch waterTempHighValue waterTempHighValueF
    waterTempLowSwitch waterTempLowValue waterTempLowValueF waterTempSettingMode
    waterTempTargetSwitch waterTempTargetValue waterTempTargetValueF zoneSensorType
    """.split()
)

DISPLAY_FIELDS = frozenset(
    """
    atType backlightSwitch devBh devBt devBth devBvpd devCh devCompany devCsm1 devCt devCt2
    devCth devCth2 devId devLight devName devTh devTt devTth deviceColor deviceLanguage
    ecOrTds ecUnit externalPort hOsc hasBacklightSwitch hasKeytoneSwitch humiCompare
    insideRoomName interchangeSensor isFlag isLeafBulitIn isLeafSensor1 isLeafSensor2
    isOnMinMaxTime isOpenDoseTime isShare keytoneSwitch leafTempOutside loadType matterSta
    offDoseTime offSpead onDoseTime onMaxTime onMinTime onSelfSpead onSpead onTime
    onTimeSwitch otaUpdating outsideRoomName photocellSwitch port powerState secFucDevEffect
    secFucDevtype secFucParamNums secFucStatus sensorDisplay sensorFlag sensorOneType
    sensorPort sensorTwoType sensorType settingMode subDeviceId subDeviceType supportOta
    targetVpdSwitch tdsUnit tempCompare toward uuid uuidType vOsc vpdCt vpdCth vpdSettingMode
    vpdTransition zoneSensorType
    """.split()
)
