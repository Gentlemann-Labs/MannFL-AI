cmake_minimum_required(VERSION 3.22)
project(MannFLAIPlugin VERSION 0.1.0 LANGUAGES C CXX)
include(FetchContent)
FetchContent_Declare(JUCE GIT_REPOSITORY https://github.com/juce-framework/JUCE.git GIT_TAG 8.0.12 GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(JUCE)
juce_add_plugin(MannFLAIPlugin
    COMPANY_NAME "Gentlemann Labs"
    BUNDLE_ID "com.gentlemannlabs.mannflai"
    PLUGIN_MANUFACTURER_CODE GtLb
    PLUGIN_CODE MfAI
    FORMATS VST3
    PRODUCT_NAME "MannFL AI"
    IS_SYNTH FALSE
    NEEDS_MIDI_INPUT FALSE
    NEEDS_MIDI_OUTPUT FALSE
    IS_MIDI_EFFECT FALSE
    NEEDS_WEB_BROWSER TRUE
    NEEDS_WEBVIEW2 TRUE
    COPY_PLUGIN_AFTER_BUILD FALSE)
target_sources(MannFLAIPlugin PRIVATE Plugin.cpp)
target_compile_features(MannFLAIPlugin PRIVATE cxx_std_17)
target_compile_definitions(MannFLAIPlugin PUBLIC JUCE_WEB_BROWSER=1 JUCE_USE_WIN_WEBVIEW2_WITH_STATIC_LINKING=1 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
target_link_libraries(MannFLAIPlugin PRIVATE juce::juce_audio_utils juce::juce_gui_extra PUBLIC juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)
