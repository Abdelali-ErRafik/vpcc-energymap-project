# Simplified explanation of V-PCC terms

Here is a simplified version of the main terms, with small examples to make them easier to understand.

## 1. GQP — Geometry Quantization Parameter

GQP controls the compression of the geometry information.

Geometry represents the 3D position and shape of points in a point cloud. GQP determines how much precision is kept when compressing this information.

- Low GQP: Keeps more geometric details, usually giving better quality but requiring more bits.
- High GQP: Removes more geometric precision, usually reducing the bitrate but also reducing quality.

Example:

Imagine a point cloud representing a person's face.

- With a low GQP, the shape of the nose and other facial details are preserved more accurately.
- With a high GQP, some details may become less precise.

## 2. CQP — Color Quantization Parameter

CQP is a general term for a parameter controlling the compression of color information.

In V-PCC, color is part of the attribute information. Quantization determines how much color precision is preserved.

- Low CQP: Usually preserves more color details.
- High CQP: Usually produces stronger color compression and may reduce visual quality.

Example:

Imagine a point cloud representing a red car.

- With a low CQP, the red color and its variations are preserved more accurately.
- With a high CQP, some color details may be lost.

Important: In the Liu (2019) paper, the terminology used is GQP and TQP (Texture Quantization Parameter), rather than CQP. In our experiment script, we use `geometry_qp` and `attribute_qp`.

## 3. Configuration Rate (Case 3)

A rate configuration is a predefined combination of encoder parameters used to produce a particular compression setting.

In our project, Case 3 uses five configurations:

| Configuration | Geometry QP | Attribute QP | Occupancy precision |
| ------------- | ----------- | ------------ | ------------------- |
| ctc-r1        | 32          | 42           | 4                   |
| ctc-r2        | 28          | 37           | 4                   |
| ctc-r3        | 24          | 32           | 4                   |
| ctc-r4        | 20          | 27           | 4                   |
| ctc-r5        | 16          | 22           | 2                   |

Example:

Suppose we encode the `longdress` point cloud:

- With `ctc-r1`, we use stronger quantization, generally producing more compression and lower quality.
- With `ctc-r5`, we use weaker quantization, generally preserving more details but producing a larger bitstream.

These configurations are predefined parameter settings. The labels `r1`, `r2`, etc. are not the actual bitrate values.

## 4. OMapRate — Occupancy Map Rate

OMapRate represents the bitrate required to encode the occupancy map.

The occupancy map tells the decoder which parts of the 2D atlas contain valid point-cloud information and which parts are empty.

Example:

Imagine a 2D image divided into small blocks:

- A value of `1` means that the block contains valid information.
- A value of `0` means that the block is empty.

The occupancy map helps the decoder identify where the useful data is located.

OMapRate measures how many bits are needed to encode this information.

## 5. GMapRate — Geometry Map Rate

GMapRate represents the bitrate required to encode the geometry map.

The geometry map contains information about the 3D positions and depth of the points.

Example:

Imagine a 3D point representing the tip of a person's nose. The geometry information helps describe its position in 3D space.

GMapRate measures how many bits are required to encode the geometry information.

## 6. TMapRate / Attribute Map Rate

TMapRate represents the bitrate required to encode the texture (color) information.

The texture or attribute map contains information about the appearance of the points, such as their colors.

Example:

Imagine the same 3D point on a person's face:

- Geometry describes where the point is located.
- Texture describes its color.

TMapRate measures how many bits are needed to encode this texture information.

In our experiment script, this information is called `attribute_bpp`. The paper may use the term TMapRate.

## 7. Total Rate

Total Rate represents the bitrate required to encode the complete point cloud.

It includes the data stored in the compressed V-PCC bitstream, including occupancy, geometry, texture/attributes, and additional information such as headers.

In our experiment script, the total rate is calculated in bits per point (bpp):

\\[ \text{Total Rate} = \frac{\text{Bitstream Size (bytes)}\times 8} {\text{Number of Input Points}} \\]

Example:

Suppose:

- Number of input points = 800,000
- Compressed bitstream size = 400,000 bytes

Then:

\\[ \text{Total Rate} = \frac{400,000 \times 8}{800,000} = 4 \text{ bpp} \\]

This means that, on average, 4 bits are used to represent each input point in the compressed bitstream.

The total rate is approximately the sum of the occupancy, geometry, and texture rates. However, it may not be exactly equal because the complete bitstream also contains headers and other information.

## Quick summary

| Term               | Simple meaning                                    |
| ------------------ | ------------------------------------------------- |
| GQP                | Controls geometry compression                     |
| CQP                | General term for controlling color compression    |
| TQP                | Texture quantization parameter used in Liu (2019) |
| Configuration Rate | Predefined combination of encoding parameters     |
| OMapRate           | Bitrate used for occupancy information            |
| GMapRate           | Bitrate used for geometry information             |
| TMapRate           | Bitrate used for texture information              |
| Total Rate         | Bitrate of the complete compressed bitstream      |

The important idea for our EnergyMapping project: These parameters and rates help us understand the compression and quality of V-PCC. We will also measure how much time, CPU resources, and energy the encoder consumes to produce those results. This allows us to study not only how well V-PCC compresses a point cloud, but also how expensive the encoding process is.