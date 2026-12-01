import QtQuick
import QtQuick.Shapes
import org.kde.kirigami as Kirigami

Shape {
    id: ring

    readonly property real diameter: 22
    readonly property real lineWidth: 2

    width: diameter
    height: diameter
    preferredRendererType: Shape.CurveRenderer

    ShapePath {
        strokeColor: Kirigami.Theme.highlightColor
        strokeWidth: ring.lineWidth
        fillColor: "transparent"
        capStyle: ShapePath.RoundCap

        PathAngleArc {
            centerX: ring.diameter / 2
            centerY: ring.diameter / 2
            radiusX: (ring.diameter - ring.lineWidth) / 2
            radiusY: radiusX
            startAngle: -90
            sweepAngle: 220
        }
    }

    RotationAnimator on rotation {
        running: ring.visible
        from: 0
        to: 360
        duration: 900
        loops: Animation.Infinite
    }
}
