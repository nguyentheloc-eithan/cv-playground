# Concepts to learn

Eight topics in learning order. Each has a small exercise that can be done with a phone clip of the pond.

## 1. Object detection

A detector returns boxes, class names and confidence scores. Learn IoU, precision, recall and what a confidence threshold trades away.

**Try it:** run YOLO26s on a pond clip and move the threshold from 0.2 to 0.6. Count what appears and disappears.

## 2. Pose estimation

A pose model returns 17 body points per person. The line from mid-hip to mid-shoulder gives the torso angle: near vertical when standing, near horizontal when lying. A camera looking steeply down shortens a standing body, so the angle alone is not reliable.

**Try it:** plot torso angle over time while you stand, sit, bend and lie down.

## 3. Tracking

Tracking joins detections into one object over time. ByteTrack also uses low-confidence boxes; a Kalman filter predicts position through short gaps.

**Try it:** walk behind a tree and see whether your ID changes.

## 4. Background subtraction

MOG2 models each pixel's usual colours and marks what does not fit. It needs no training and is fast, but ripples, shadows and rain break its assumptions.

**Try it:** compare the foreground mask on still water and in rain.

## 5. Camera geometry

A homography maps image points on flat ground to metres. It holds only for points **on the ground**. One camera cannot tell a high, near object from a low, far one, so an object in the air may appear to be over the water when it is not.

**Try it:** mark four measured points around the pond, then check a fifth distance.

## 6. Reasoning over time

A fall is a sequence, not a posture. Start with a state machine and explicit rules. If they are not enough, use a small GRU or TCN over keypoints, and only then a graph network such as ST-GCN.

**Try it:** separate "lies down slowly" from "falls" using only hip speed.

## 7. Honest evaluation

Count events, not frames. Learn event recall, false alarms per day, confidence intervals and data leakage. Two neighbouring frames are almost the same picture, so splitting them between train and test inflates the score.

**Try it:** work out why 19 of 20 detected does not prove 95%.

## 8. Real-time systems

RTSP, buffering, latency, reconnecting and back-pressure. When processing falls behind, drop old frames; a queue that grows turns a 1-second alert into a 1-minute alert.

**Try it:** unplug the camera and check that the stream recovers alone.
