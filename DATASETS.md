# Dataset intake and evaluation order

Reviewed 2026-12-13. Archive sizes refer to the indicated portion only.
Allow additional space for extraction, derived representations and logs.
Any unknown access condition, right to use, archive size or checksum blocks
acquisition until resolved. No transfers or license acceptances were made
during this review. A publisher link alone does not establish access.

## Start with local evidence

The TUM manifest uses archive URLs and SHA-256 hashes from
[slam-lab](https://github.com/johnhenning/slam-lab/blob/main/src/slam_lab/benchmark.py).
Both files verified against local bytes. This verifies integrity only.
Use xyz for a short translation baseline, then desk for viewpoint changes.
Score coverage, ATE, RPE and sensor-to-estimate deadlines. Hold out motion
capture from tracking. Attribute J. Sturm et al., *A Benchmark for the
Evaluation of RGB-D SLAM Systems*, IROS 2012.

| Priority and use | Source and access | Terms and storage |
|---|---|---|
| 0 · Indoor RGB-D | [TUM RGB-D](https://cvg.cit.tum.de/data/datasets/rgbd-dataset), public sequence archives | CC BY 4.0 unless otherwise specified. Local xyz 448,204,271 B and desk 344,011,403 B |
| 1 · Pedestrian interactions | [ETH BIWI](https://vision.ee.ethz.ch/datsets.html), annotations only | Research and citation required, 397 KB. Verify split conventions before forecasting |
| 1 · Campus revisits | [NCLT](https://robots.engin.umich.edu/nclt/), direct archives by date | ODbL database and DbCL contents. 2012-01-08 Hokuyo 137 MB plus sensors 114 MB. Pair with another date for change tests |
| 1 · Aerial stereo and IMU | [EuRoC](https://www.research-collection.ethz.ch/items/bcaf173e-5dac-484b-bc37-faf97a594f1f), open ETH archive | In copyright, noncommercial use permitted. Vicon room 1 ZIP 5,762.35 MB. Prefer existing V1_01_easy |
| 1 · Driving odometry | [KITTI](https://www.cvlibs.net/datasets/kitti/), [portal](https://www.cvlibs.net/datasets/kitti/eval_odometry.php) | CC BY-NC-SA 3.0. Check login. Calibration 1 MB, grayscale 22 GB, LiDAR 80 GB |
| 2 · Semantic driving | [KITTI-360](https://www.cvlibs.net/datasets/kitti-360/index.php), [chunk scripts](https://www.cvlibs.net/datasets/kitti-360/download.php) | CC BY-NC-SA 3.0. Full Velodyne 119G, check one drive first |
| 2 · Seasonal radar and LiDAR | [Boreas](https://registry.opendata.aws/boreas/), [unsigned S3 selections](https://github.com/utiasASRL/pyboreas) | CC BY 4.0. Inventory one sensor and traversal, bytes pending |
| 2 · Handheld localization | [Newer College](https://ori-drs.github.io/newer-college-dataset/download/), form | CC BY-NC-SA 4.0 for academic use, bytes pending |
| 2 · Urban interaction | [nuScenes](https://www.nuscenes.org/data-format), registration and login | Noncommercial download, check mini terms and bytes |
| 2 · Motion forecasting | [Waymo Open](https://waymo.com/intl/jp/open/about/), agreement | Noncommercial research. Verify account access and shard size |
| 2 · Crowd forecasting | [UCY](https://graphics.cs.ucy.ac.cy/index.php/portfolio), crowd annotations | Public listing. License and bytes unresolved. Keep separate from ETH |
| 2 · Indoor reconstruction | [ScanNet](https://github.com/ScanNet/ScanNet), institutional email and terms form | Approval outstanding. Check one scene size before use |
| 2 · Indoor rendering | [Replica](https://github.com/facebookresearch/Replica-Dataset), download script | [Custom research terms](https://github.com/facebookresearch/Replica-Dataset/blob/main/LICENSE), archive size pending |
| 2 · Embodied navigation | [HM3D](https://aihabitat.org/datasets/hm3d/), Matterport agreement | Academic noncommercial. [Minival v0.2](https://github.com/matterport/habitat-matterport-3dresearch) Habitat 390M, semantic annotations 240.6M |
| Hold · Long-term driving | [Oxford RobotCar](https://robotcar-dataset.robots.ox.ac.uk/downloads/) | Publisher announced withdrawal on 2026-10-22. Do not fetch historical 200 MB sample. Recheck terms on reopening |

## Simulation alongside replay

Keep the local warehouse cart for repeatable obstruction and crossing trials.
Report contact, goal error, minimum clearance and late ticks. Compare
[Humanoid-v5](https://gymnasium.farama.org/environments/mujoco/humanoid/)
against passive motion using return and time upright across matched seeds.
For future manipulation trials prioritize [Fetch Pick and Place](https://robotics.farama.org/envs/fetch/pick_and_place/)
before [in-hand block manipulation](https://robotics.farama.org/envs/shadow_dexterous_hand/manipulate_block/).
Check model asset licenses and dependency footprint before adding either.
These are proposed experiments. No new benchmark scores are claimed here.
