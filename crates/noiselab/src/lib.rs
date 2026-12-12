use bevy::prelude::{
    AlignItems, App, Camera2d, ClearColor, Color, Commands, DefaultPlugins, Justify,
    JustifyContent, Node, PluginGroup as _, Startup, Text, TextColor, TextFont, TextLayout, Val,
    Window, WindowPlugin, default,
};
use bevy::winit::WinitSettings;

/// Builds and runs the `noiselab` application.
///
/// # Panics
///
/// Panics if Bevy fails to start the app loop (for example, no display server
/// is reachable).
pub fn run() {
    App::new()
        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(window_settings()),
            ..default()
        }))
        .insert_resource(ClearColor(Color::srgb(0.1, 0.1, 0.12)))
        .insert_resource(web_winit_settings())
        .add_systems(Startup, setup)
        .run();
}

/// Browser window: the canvas lives in `web/index.html`, so the window fills
/// its container. The fixed resolution only covers the frames before winit's
/// ResizeObserver reports the real size (WebGPU needs a non-zero buffer).
#[cfg(target_arch = "wasm32")]
#[must_use]
fn window_settings() -> Window {
    Window {
        title: "noiselab".into(),
        canvas: Some("#bevy".into()),
        fit_canvas_to_parent: true,
        resolution: (1280, 720).into(),
        ..default()
    }
}

#[cfg(not(target_arch = "wasm32"))]
/// Desktop window: title only, everything else default.
#[must_use]
fn window_settings() -> Window {
    Window {
        title: "NoiseLab".into(),
        ..default()
    }
}

/// On the web, `game()` freezes the app when the tab loses focus (rAF stops
/// too); `continuous()` keeps it updating.
#[cfg(target_arch = "wasm32")]
#[must_use]
fn web_winit_settings() -> WinitSettings {
    WinitSettings::continuous()
}

#[cfg(not(target_arch = "wasm32"))]
/// Bevy's default update mode (reacts to focus; fine on desktop).
#[must_use]
fn web_winit_settings() -> WinitSettings {
    WinitSettings::game()
}

/// Spawns the camera and a full-window container that centers the placeholder
/// text. The text is a child because `align_items`/`justify_content` arrange
/// children, not the node itself.
fn setup(mut commands: Commands) {
    commands.spawn(Camera2d);

    commands
        .spawn(Node {
            width: Val::Percent(100.0),
            height: Val::Percent(100.0),
            align_items: AlignItems::Center,
            justify_content: JustifyContent::Center,
            ..default()
        })
        .with_children(|container| {
            container.spawn((
                Text::new("Work in progress."),
                TextFont::from_font_size(48.0),
                TextColor(Color::srgb(0.9, 0.9, 0.9)),
                TextLayout::justify(Justify::Center),
            ));
        });
}

#[cfg(test)]
mod tests;
