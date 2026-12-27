/* 自动生成 · 由 scripts/build_data_model.py 从 db/data_model.yaml 派生，请勿手改 */
window.MFG_V2 = {
  "version": "2.0.0",
  "port_registry": {
    "gateway": 20000,
    "identity": 20001,
    "integration": 20002,
    "local_site": 20010,
    "mes": 20012,
    "domain_m1": 21001,
    "domain_m2": 21002,
    "domain_m3": 21003,
    "domain_m4": 21004,
    "domain_m5": 21005,
    "domain_m6": 21006,
    "domain_m7": 21007,
    "domain_m8": 21008,
    "domain_m9": 21009,
    "domain_m10": 21010,
    "domain_m11": 21011,
    "domain_m12": 21012,
    "subsystem_local_from": 22001,
    "subsystem_local_to": 22180,
    "subsystem_reserved_from": 22181,
    "subsystem_reserved_to": 22999,
    "loki": 30000,
    "tempo": 30001,
    "prometheus": 30002,
    "grafana": 30003,
    "postgresql": 40001,
    "redis": 40002,
    "rabbitmq": 40003,
    "mqtt": 40004,
    "object_storage": 40005
  },
  "core_table_count": 19,
  "domain_table_count": 39,
  "total_table_count": 58,
  "system_count": 180,
  "p0_count": 21,
  "domains": [
    {
      "schema": "m1",
      "code": "M1",
      "name": "研发设计与产品工程",
      "port": 21001,
      "owner_role": "研发中心 / 工艺部",
      "api": "/api/domain-m1",
      "system_count": 18,
      "p0": [
        "M1-01",
        "M1-03",
        "M1-06",
        "M1-11",
        "M1-14"
      ],
      "systems": [
        {
          "id": "M1-01",
          "name": "产品生命周期管理",
          "priority": "P0",
          "abbr": "PLM"
        },
        {
          "id": "M1-02",
          "name": "产品数据管理",
          "priority": "P1",
          "abbr": "PDM"
        },
        {
          "id": "M1-03",
          "name": "计算机辅助设计（机械）",
          "priority": "P0",
          "abbr": "CAD"
        },
        {
          "id": "M1-04",
          "name": "计算机辅助工程仿真",
          "priority": "P1",
          "abbr": "CAE"
        },
        {
          "id": "M1-05",
          "name": "计算机辅助制造（数控编程）",
          "priority": "P1",
          "abbr": "CAM"
        },
        {
          "id": "M1-06",
          "name": "计算机辅助工艺规划",
          "priority": "P0",
          "abbr": "CAPP"
        },
        {
          "id": "M1-07",
          "name": "制造工艺规划与工艺BOM",
          "priority": "P1",
          "abbr": "MPM/BOP"
        },
        {
          "id": "M1-08",
          "name": "可制造性与装配性分析",
          "priority": "P2",
          "abbr": "DFM/DFA"
        },
        {
          "id": "M1-09",
          "name": "电子设计自动化",
          "priority": "P2",
          "abbr": "EDA/ECAD"
        },
        {
          "id": "M1-10",
          "name": "需求管理与系统工程",
          "priority": "P2",
          "abbr": "RM"
        },
        {
          "id": "M1-11",
          "name": "产品质量先期策划与新品导入",
          "priority": "P0",
          "abbr": "APQP/NPI"
        },
        {
          "id": "M1-12",
          "name": "失效模式与影响分析",
          "priority": "P1",
          "abbr": "FMEA"
        },
        {
          "id": "M1-13",
          "name": "试验验证与试验数据管理",
          "priority": "P1",
          "abbr": "DVP&R/TDM"
        },
        {
          "id": "M1-14",
          "name": "工程变更管理",
          "priority": "P0",
          "abbr": "ECN/ECO"
        },
        {
          "id": "M1-15",
          "name": "技术文档与受控发放",
          "priority": "P1",
          "abbr": "DCC"
        },
        {
          "id": "M1-16",
          "name": "配方与工艺参数管理",
          "priority": "P2",
          "abbr": "Recipe/BOP"
        },
        {
          "id": "M1-17",
          "name": "三维工艺仿真与虚拟调试",
          "priority": "P2",
          "abbr": "Virtual Commissioning"
        },
        {
          "id": "M1-18",
          "name": "材料与法规合规管理",
          "priority": "P2",
          "abbr": "IMDS/RoHS"
        }
      ],
      "tables": [
        {
          "schema": "m1",
          "code": "M1",
          "domain": "研发设计与产品工程",
          "port": 21001,
          "table": "m1.eng_document",
          "key": "doc_no",
          "comment": "图文档与 CAD 模型版本登记（M1-01/M1-03）",
          "columns": [
            {
              "name": "doc_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "图文档编号"
            },
            {
              "name": "doc_type",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "图纸/模型/工艺文件"
            },
            {
              "name": "title",
              "type": "VARCHAR(256)",
              "nullable": true,
              "note": "图文档名称"
            },
            {
              "name": "product_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "所属产品编码"
            },
            {
              "name": "doc_version",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "版本号"
            },
            {
              "name": "revision_state",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "修订状态"
            },
            {
              "name": "file_ref",
              "type": "VARCHAR(256)",
              "nullable": true,
              "note": "对象存储引用名，不含真实路径"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "product_code",
            "revision_state"
          ],
          "states": [
            "DRAFT",
            "REVIEW",
            "RELEASED",
            "OBSOLETE"
          ],
          "transitions": {
            "DRAFT": [
              "REVIEW"
            ],
            "REVIEW": [
              "RELEASED",
              "DRAFT"
            ],
            "RELEASED": [
              "OBSOLETE"
            ],
            "OBSOLETE": []
          }
        },
        {
          "schema": "m1",
          "code": "M1",
          "domain": "研发设计与产品工程",
          "port": 21001,
          "table": "m1.eng_bom",
          "key": "bom_no",
          "comment": "EBOM/MBOM 层级行（M1-01/M1-06）",
          "columns": [
            {
              "name": "bom_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "BOM 行编号"
            },
            {
              "name": "parent_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "父项物料"
            },
            {
              "name": "child_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "子项物料"
            },
            {
              "name": "qty_per",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "单位用量"
            },
            {
              "name": "bom_type",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "EBOM/MBOM/SBOM"
            },
            {
              "name": "ecn_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "生效变更单"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "BOM 状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "parent_code",
            "child_code",
            "status"
          ],
          "states": [
            "DRAFT",
            "REVIEW",
            "RELEASED",
            "OBSOLETE"
          ],
          "transitions": {
            "DRAFT": [
              "REVIEW"
            ],
            "REVIEW": [
              "RELEASED",
              "DRAFT"
            ],
            "RELEASED": [
              "OBSOLETE"
            ],
            "OBSOLETE": []
          }
        },
        {
          "schema": "m1",
          "code": "M1",
          "domain": "研发设计与产品工程",
          "port": 21001,
          "table": "m1.eng_ecn",
          "key": "ecn_no",
          "comment": "工程变更单 ECR/ECO/ECN（M1-14）",
          "columns": [
            {
              "name": "ecn_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "变更单编号"
            },
            {
              "name": "change_type",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "ECR/ECO/ECN"
            },
            {
              "name": "affected_item",
              "type": "VARCHAR(128)",
              "nullable": true,
              "note": "受影响物料或图文档"
            },
            {
              "name": "reason",
              "type": "TEXT",
              "nullable": true,
              "note": "变更原因"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "审批状态"
            },
            {
              "name": "effective_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "计划生效时间"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "status",
            "effective_at"
          ],
          "states": [
            "DRAFT",
            "SUBMITTED",
            "APPROVED",
            "IMPLEMENTED",
            "REJECTED"
          ],
          "transitions": {
            "DRAFT": [
              "SUBMITTED"
            ],
            "SUBMITTED": [
              "APPROVED",
              "REJECTED"
            ],
            "APPROVED": [
              "IMPLEMENTED"
            ],
            "IMPLEMENTED": [],
            "REJECTED": []
          }
        },
        {
          "schema": "m1",
          "code": "M1",
          "domain": "研发设计与产品工程",
          "port": 21001,
          "table": "m1.eng_npi_project",
          "key": "project_no",
          "comment": "新品导入 NPI 与阶段门禁（M1-11）",
          "columns": [
            {
              "name": "project_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "NPI 项目编号"
            },
            {
              "name": "product_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "目标产品"
            },
            {
              "name": "phase",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "试制/小批/量产"
            },
            {
              "name": "gate_code",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "当前门禁"
            },
            {
              "name": "owner_role",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "项目负责人角色"
            },
            {
              "name": "due_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "节点计划时间"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "product_code",
            "gate_code"
          ],
          "states": [
            "G0",
            "G1",
            "G2",
            "G3",
            "G4",
            "G5",
            "CLOSED"
          ],
          "transitions": {
            "G0": [
              "G1"
            ],
            "G1": [
              "G2"
            ],
            "G2": [
              "G3"
            ],
            "G3": [
              "G4"
            ],
            "G4": [
              "G5"
            ],
            "G5": [
              "CLOSED"
            ],
            "CLOSED": []
          }
        }
      ]
    },
    {
      "schema": "m2",
      "code": "M2",
      "name": "计划与供应链",
      "port": 21002,
      "owner_role": "计划部 / 采购部",
      "api": "/api/domain-m2",
      "system_count": 16,
      "p0": [
        "M2-01",
        "M2-02",
        "M2-03"
      ],
      "systems": [
        {
          "id": "M2-01",
          "name": "企业资源计划",
          "priority": "P0",
          "abbr": "ERP"
        },
        {
          "id": "M2-02",
          "name": "物料需求计划",
          "priority": "P0",
          "abbr": "MRP"
        },
        {
          "id": "M2-03",
          "name": "高级计划与排程",
          "priority": "P0",
          "abbr": "APS"
        },
        {
          "id": "M2-04",
          "name": "产销协同计划",
          "priority": "P1",
          "abbr": "S&OP"
        },
        {
          "id": "M2-05",
          "name": "需求预测与计划",
          "priority": "P1",
          "abbr": "Demand Planning"
        },
        {
          "id": "M2-06",
          "name": "产能规划与负荷平衡",
          "priority": "P1",
          "abbr": "CRP/RCCP"
        },
        {
          "id": "M2-07",
          "name": "交期承诺与订单评审",
          "priority": "P1",
          "abbr": "ATP/CTP"
        },
        {
          "id": "M2-08",
          "name": "订单管理",
          "priority": "P1",
          "abbr": "OMS"
        },
        {
          "id": "M2-09",
          "name": "电子招采与询比价",
          "priority": "P1",
          "abbr": "e-Sourcing"
        },
        {
          "id": "M2-10",
          "name": "供应商关系管理",
          "priority": "P1",
          "abbr": "SRM"
        },
        {
          "id": "M2-11",
          "name": "供应商协同门户",
          "priority": "P1",
          "abbr": "SRM Portal"
        },
        {
          "id": "M2-12",
          "name": "委外加工管理",
          "priority": "P1",
          "abbr": "Subcontracting"
        },
        {
          "id": "M2-13",
          "name": "供应链控制塔与风险预警",
          "priority": "P2",
          "abbr": "SCCT"
        },
        {
          "id": "M2-14",
          "name": "智能补货与库存优化",
          "priority": "P2",
          "abbr": "Inventory Optimization"
        },
        {
          "id": "M2-15",
          "name": "关务与贸易合规管理",
          "priority": "P2",
          "abbr": "GTS"
        },
        {
          "id": "M2-16",
          "name": "采购成本与价格管理",
          "priority": "P2",
          "abbr": "PPV/Cost"
        }
      ],
      "tables": [
        {
          "schema": "m2",
          "code": "M2",
          "domain": "计划与供应链",
          "port": 21002,
          "table": "m2.plan_demand",
          "key": "demand_no",
          "comment": "客户需求与预测（M2-01/M2-02）",
          "columns": [
            {
              "name": "demand_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "需求单号"
            },
            {
              "name": "source_system",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "来源系统 ID"
            },
            {
              "name": "product_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "产品编码"
            },
            {
              "name": "qty",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "需求数量"
            },
            {
              "name": "due_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "需求交期"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "需求状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "product_code",
            "status",
            "due_at"
          ],
          "states": [
            "OPEN",
            "CONFIRMED",
            "PLANNED",
            "CLOSED"
          ],
          "transitions": {
            "OPEN": [
              "CONFIRMED",
              "CLOSED"
            ],
            "CONFIRMED": [
              "PLANNED",
              "CLOSED"
            ],
            "PLANNED": [
              "CLOSED"
            ],
            "CLOSED": []
          }
        },
        {
          "schema": "m2",
          "code": "M2",
          "domain": "计划与供应链",
          "port": 21002,
          "table": "m2.plan_mrp_run",
          "key": "run_no",
          "comment": "MRP 运算批次与 shortage 汇总（M2-02）",
          "columns": [
            {
              "name": "run_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "运算批次号"
            },
            {
              "name": "horizon_start",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "计划起期"
            },
            {
              "name": "horizon_end",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "计划止期"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "运算状态"
            },
            {
              "name": "shortage_count",
              "type": "INTEGER",
              "nullable": true,
              "note": "缺料条目数"
            },
            {
              "name": "result_ref",
              "type": "VARCHAR(128)",
              "nullable": true,
              "note": "运算结果归档引用"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "status",
            "horizon_start"
          ],
          "states": [
            "QUEUED",
            "RUNNING",
            "SUCCEEDED",
            "FAILED"
          ],
          "transitions": {
            "QUEUED": [
              "RUNNING"
            ],
            "RUNNING": [
              "SUCCEEDED",
              "FAILED"
            ],
            "SUCCEEDED": [],
            "FAILED": [
              "QUEUED"
            ]
          }
        },
        {
          "schema": "m2",
          "code": "M2",
          "domain": "计划与供应链",
          "port": 21002,
          "table": "m2.plan_supply_order",
          "key": "order_no",
          "comment": "采购与委外订单（M2-01）",
          "columns": [
            {
              "name": "order_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "采购订单号"
            },
            {
              "name": "item_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "物料编码"
            },
            {
              "name": "qty",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "订购数量"
            },
            {
              "name": "supplier_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "供应商编码"
            },
            {
              "name": "promised_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "承诺到货时间"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "订单状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "item_code",
            "supplier_code",
            "status"
          ],
          "states": [
            "DRAFT",
            "ISSUED",
            "PARTIAL",
            "RECEIVED",
            "CANCELLED"
          ],
          "transitions": {
            "DRAFT": [
              "ISSUED",
              "CANCELLED"
            ],
            "ISSUED": [
              "PARTIAL",
              "RECEIVED",
              "CANCELLED"
            ],
            "PARTIAL": [
              "RECEIVED",
              "CANCELLED"
            ],
            "RECEIVED": [],
            "CANCELLED": []
          }
        },
        {
          "schema": "m2",
          "code": "M2",
          "domain": "计划与供应链",
          "port": 21002,
          "table": "m2.plan_aps_schedule",
          "key": "schedule_no",
          "comment": "APS 有限产能排程（M2-03）",
          "columns": [
            {
              "name": "schedule_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "排程编号"
            },
            {
              "name": "work_order_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "工单号"
            },
            {
              "name": "line_code",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "产线编码"
            },
            {
              "name": "planned_start",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "计划开工"
            },
            {
              "name": "planned_end",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "计划完工"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "排程状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "work_order_no",
            "line_code",
            "status"
          ],
          "states": [
            "DRAFT",
            "RELEASED",
            "FROZEN",
            "DISPATCHED"
          ],
          "transitions": {
            "DRAFT": [
              "RELEASED"
            ],
            "RELEASED": [
              "FROZEN",
              "DRAFT"
            ],
            "FROZEN": [
              "DISPATCHED"
            ],
            "DISPATCHED": []
          }
        }
      ]
    },
    {
      "schema": "m3",
      "code": "M3",
      "name": "生产运营与制造执行",
      "port": 21003,
      "owner_role": "制造部 / 生产运营中心",
      "api": "/api/domain-m3",
      "system_count": 20,
      "p0": [
        "M3-01",
        "M3-09"
      ],
      "systems": [
        {
          "id": "M3-01",
          "name": "制造执行系统",
          "priority": "P0",
          "abbr": "MES"
        },
        {
          "id": "M3-02",
          "name": "制造运营管理平台",
          "priority": "P1",
          "abbr": "MOM"
        },
        {
          "id": "M3-03",
          "name": "车间排产与派工调度",
          "priority": "P1",
          "abbr": "Scheduling/Dispatch"
        },
        {
          "id": "M3-04",
          "name": "电子作业指导书",
          "priority": "P1",
          "abbr": "eSOP"
        },
        {
          "id": "M3-05",
          "name": "报工与工时管理",
          "priority": "P1",
          "abbr": "Labor Tracking"
        },
        {
          "id": "M3-06",
          "name": "安灯与异常响应系统",
          "priority": "P1",
          "abbr": "Andon"
        },
        {
          "id": "M3-07",
          "name": "在制品追踪与防错",
          "priority": "P1",
          "abbr": "WIP/Poka-Yoke"
        },
        {
          "id": "M3-08",
          "name": "序列号与单件追溯",
          "priority": "P1",
          "abbr": "Serialization"
        },
        {
          "id": "M3-09",
          "name": "产品族谱与全链路追溯",
          "priority": "P0",
          "abbr": "Genealogy"
        },
        {
          "id": "M3-10",
          "name": "生产绩效与OEE分析",
          "priority": "P1",
          "abbr": "Performance/OEE"
        },
        {
          "id": "M3-11",
          "name": "产线平衡与节拍分析",
          "priority": "P2",
          "abbr": "Line Balancing"
        },
        {
          "id": "M3-12",
          "name": "快速换型管理",
          "priority": "P2",
          "abbr": "SMED"
        },
        {
          "id": "M3-13",
          "name": "工装夹具与治具管理",
          "priority": "P2",
          "abbr": "Tooling/Fixture"
        },
        {
          "id": "M3-14",
          "name": "上料防错与料站管理",
          "priority": "P1",
          "abbr": "SMT/Feeder Check"
        },
        {
          "id": "M3-15",
          "name": "标识与标签管理",
          "priority": "P1",
          "abbr": "Labeling"
        },
        {
          "id": "M3-16",
          "name": "刀具寿命管理",
          "priority": "P2",
          "abbr": "Tool Life"
        },
        {
          "id": "M3-17",
          "name": "试制与样件管理",
          "priority": "P2",
          "abbr": "Prototype Shop Floor"
        },
        {
          "id": "M3-18",
          "name": "技能矩阵与上岗资格管理",
          "priority": "P2",
          "abbr": "Skill Matrix"
        },
        {
          "id": "M3-19",
          "name": "多工厂MES模板治理",
          "priority": "P1",
          "abbr": "Multi-site Template"
        },
        {
          "id": "M3-20",
          "name": "工位智能终端",
          "priority": "P2",
          "abbr": "Operation Terminal"
        }
      ],
      "tables": [
        {
          "schema": "m3",
          "code": "M3",
          "domain": "生产运营与制造执行",
          "port": 21003,
          "table": "m3.op_routing",
          "key": "routing_no",
          "comment": "工艺路线与工序工时（M1-06/M3-01）",
          "columns": [
            {
              "name": "routing_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "工艺路线行号"
            },
            {
              "name": "product_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "产品编码"
            },
            {
              "name": "operation_no",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "工序号"
            },
            {
              "name": "work_center",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "工作中心"
            },
            {
              "name": "std_minutes",
              "type": "NUMERIC(12,3)",
              "nullable": true,
              "note": "标准工时（分钟）"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "路线状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "product_code",
            "operation_no",
            "status"
          ],
          "states": [
            "DRAFT",
            "RELEASED",
            "OBSOLETE"
          ],
          "transitions": {
            "DRAFT": [
              "RELEASED"
            ],
            "RELEASED": [
              "OBSOLETE"
            ],
            "OBSOLETE": []
          }
        },
        {
          "schema": "m3",
          "code": "M3",
          "domain": "生产运营与制造执行",
          "port": 21003,
          "table": "m3.op_operation_report",
          "key": "report_no",
          "comment": "工序报工记录（M3-01，CH-06）",
          "columns": [
            {
              "name": "report_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "报工单号"
            },
            {
              "name": "work_order_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "工单号"
            },
            {
              "name": "operation_no",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "工序号"
            },
            {
              "name": "qty",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "报工数量"
            },
            {
              "name": "batch_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "产出批次"
            },
            {
              "name": "operator",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "报工人员或角色"
            },
            {
              "name": "report_state",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "报工状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "work_order_no",
            "operation_no",
            "batch_no"
          ],
          "states": [
            "POSTED",
            "VERIFIED",
            "REVERSED"
          ],
          "transitions": {
            "POSTED": [
              "VERIFIED",
              "REVERSED"
            ],
            "VERIFIED": [
              "REVERSED"
            ],
            "REVERSED": []
          }
        },
        {
          "schema": "m3",
          "code": "M3",
          "domain": "生产运营与制造执行",
          "port": 21003,
          "table": "m3.op_genealogy_edge",
          "key": "edge_no",
          "comment": "批次谱系关系边（M3-09，CH-08）",
          "columns": [
            {
              "name": "edge_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "谱系边号"
            },
            {
              "name": "parent_batch_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "上游批次"
            },
            {
              "name": "child_batch_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "下游批次"
            },
            {
              "name": "relation_type",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "INPUT/OUTPUT/REWORK"
            },
            {
              "name": "qty",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "关联数量"
            },
            {
              "name": "occurred_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "发生时间"
            },
            {
              "name": "edge_state",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "谱系边状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "parent_batch_no",
            "child_batch_no",
            "relation_type"
          ],
          "states": [
            "ACTIVE",
            "VOID"
          ],
          "transitions": {
            "ACTIVE": [
              "VOID"
            ],
            "VOID": []
          }
        }
      ]
    },
    {
      "schema": "m4",
      "code": "M4",
      "name": "仓储物流与场内配送",
      "port": 21004,
      "owner_role": "物流部 / 仓储中心",
      "api": "/api/domain-m4",
      "system_count": 12,
      "p0": [
        "M4-01"
      ],
      "systems": [
        {
          "id": "M4-01",
          "name": "仓储管理系统",
          "priority": "P0",
          "abbr": "WMS"
        },
        {
          "id": "M4-02",
          "name": "仓库控制系统",
          "priority": "P1",
          "abbr": "WCS"
        },
        {
          "id": "M4-03",
          "name": "自动化立体仓库",
          "priority": "P2",
          "abbr": "AS/RS"
        },
        {
          "id": "M4-04",
          "name": "AGV/AMR调度系统",
          "priority": "P1",
          "abbr": "RCS"
        },
        {
          "id": "M4-05",
          "name": "厂内物流与线边配送",
          "priority": "P1",
          "abbr": "Milk-run/Line-side"
        },
        {
          "id": "M4-06",
          "name": "电子标签与拣选系统",
          "priority": "P2",
          "abbr": "PTL/DPS"
        },
        {
          "id": "M4-07",
          "name": "托盘与循环载具管理",
          "priority": "P2",
          "abbr": "Returnable Container"
        },
        {
          "id": "M4-08",
          "name": "月台预约与收货管理",
          "priority": "P2",
          "abbr": "Dock Scheduling"
        },
        {
          "id": "M4-09",
          "name": "运输管理系统",
          "priority": "P1",
          "abbr": "TMS"
        },
        {
          "id": "M4-10",
          "name": "供应商管理库存与寄售协同",
          "priority": "P2",
          "abbr": "VMI/Consignment"
        },
        {
          "id": "M4-11",
          "name": "物流可视化与在途追踪",
          "priority": "P2",
          "abbr": "In-transit Visibility"
        },
        {
          "id": "M4-12",
          "name": "装箱发运与ASN协同",
          "priority": "P1",
          "abbr": "Packing/ASN"
        }
      ],
      "tables": [
        {
          "schema": "m4",
          "code": "M4",
          "domain": "仓储物流与场内配送",
          "port": 21004,
          "table": "m4.wms_location",
          "key": "location_code",
          "comment": "仓库库位主数据（M4-01）",
          "columns": [
            {
              "name": "location_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "库位编码"
            },
            {
              "name": "warehouse_code",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "仓库编码"
            },
            {
              "name": "zone_code",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "库区编码"
            },
            {
              "name": "storage_type",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "存储类型"
            },
            {
              "name": "capacity_qty",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "容量"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "库位状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "warehouse_code",
            "zone_code",
            "status"
          ],
          "states": [
            "ACTIVE",
            "FROZEN",
            "DISABLED"
          ],
          "transitions": {
            "ACTIVE": [
              "FROZEN",
              "DISABLED"
            ],
            "FROZEN": [
              "ACTIVE",
              "DISABLED"
            ],
            "DISABLED": []
          }
        },
        {
          "schema": "m4",
          "code": "M4",
          "domain": "仓储物流与场内配送",
          "port": 21004,
          "table": "m4.wms_inventory",
          "key": "inventory_no",
          "comment": "批次库存与可用量（M4-01，FIFO）",
          "columns": [
            {
              "name": "inventory_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "库存记录号"
            },
            {
              "name": "material_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "物料编码"
            },
            {
              "name": "batch_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "批次号"
            },
            {
              "name": "location_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "库位编码"
            },
            {
              "name": "qty_on_hand",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "现存量"
            },
            {
              "name": "qty_reserved",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "预留量"
            },
            {
              "name": "stock_state",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "库存状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "material_code",
            "batch_no",
            "location_code"
          ],
          "states": [
            "AVAILABLE",
            "QUARANTINE",
            "BLOCKED"
          ],
          "transitions": {
            "AVAILABLE": [
              "QUARANTINE",
              "BLOCKED"
            ],
            "QUARANTINE": [
              "AVAILABLE",
              "BLOCKED"
            ],
            "BLOCKED": [
              "AVAILABLE"
            ]
          }
        },
        {
          "schema": "m4",
          "code": "M4",
          "domain": "仓储物流与场内配送",
          "port": 21004,
          "table": "m4.wms_delivery_order",
          "key": "delivery_no",
          "comment": "线边配送单（M4-01，CH-06）",
          "columns": [
            {
              "name": "delivery_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "配送单号"
            },
            {
              "name": "work_order_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "配送目标工单"
            },
            {
              "name": "material_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "物料编码"
            },
            {
              "name": "qty",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "配送数量"
            },
            {
              "name": "to_location",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "线边库位"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "配送状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "work_order_no",
            "material_code",
            "status"
          ],
          "states": [
            "CREATED",
            "DISPATCHED",
            "DELIVERED",
            "CONFIRMED"
          ],
          "transitions": {
            "CREATED": [
              "DISPATCHED"
            ],
            "DISPATCHED": [
              "DELIVERED"
            ],
            "DELIVERED": [
              "CONFIRMED"
            ],
            "CONFIRMED": []
          }
        }
      ]
    },
    {
      "schema": "m5",
      "code": "M5",
      "name": "质量与实验室",
      "port": 21005,
      "owner_role": "质量部 / 实验室",
      "api": "/api/domain-m5",
      "system_count": 16,
      "p0": [
        "M5-01"
      ],
      "systems": [
        {
          "id": "M5-01",
          "name": "质量管理系统",
          "priority": "P0",
          "abbr": "QMS"
        },
        {
          "id": "M5-02",
          "name": "检验执行与检验计划",
          "priority": "P1",
          "abbr": "Inspection"
        },
        {
          "id": "M5-03",
          "name": "统计过程控制",
          "priority": "P1",
          "abbr": "SPC"
        },
        {
          "id": "M5-04",
          "name": "测量系统分析",
          "priority": "P1",
          "abbr": "MSA"
        },
        {
          "id": "M5-05",
          "name": "量检具与校准管理",
          "priority": "P1",
          "abbr": "Gauge & Calibration"
        },
        {
          "id": "M5-06",
          "name": "实验室信息管理系统",
          "priority": "P1",
          "abbr": "LIMS"
        },
        {
          "id": "M5-07",
          "name": "可靠性试验与寿命测试管理",
          "priority": "P2",
          "abbr": "Reliability"
        },
        {
          "id": "M5-08",
          "name": "不合格品与MRB管理",
          "priority": "P1",
          "abbr": "NCR/MRB"
        },
        {
          "id": "M5-09",
          "name": "纠正预防措施与8D",
          "priority": "P1",
          "abbr": "CAPA/8D"
        },
        {
          "id": "M5-10",
          "name": "供应商质量管理",
          "priority": "P1",
          "abbr": "SQM/SCAR"
        },
        {
          "id": "M5-11",
          "name": "质量成本管理",
          "priority": "P2",
          "abbr": "COQ"
        },
        {
          "id": "M5-12",
          "name": "质量追溯与召回管理",
          "priority": "P1",
          "abbr": "Recall"
        },
        {
          "id": "M5-13",
          "name": "质量门与放行管理",
          "priority": "P1",
          "abbr": "Quality Gate"
        },
        {
          "id": "M5-14",
          "name": "质量分析与预警平台",
          "priority": "P2",
          "abbr": "Quality Analytics"
        },
        {
          "id": "M5-15",
          "name": "在线测量与检测数据采集",
          "priority": "P2",
          "abbr": "EDC"
        },
        {
          "id": "M5-16",
          "name": "首件检验管理",
          "priority": "P1",
          "abbr": "FAI"
        }
      ],
      "tables": [
        {
          "schema": "m5",
          "code": "M5",
          "domain": "质量与实验室",
          "port": 21005,
          "table": "m5.qms_control_plan",
          "key": "plan_no",
          "comment": "检验计划与公差（M5-01）",
          "columns": [
            {
              "name": "plan_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "检验计划号"
            },
            {
              "name": "product_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "产品编码"
            },
            {
              "name": "operation_no",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "检验工序"
            },
            {
              "name": "char_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "特性编码"
            },
            {
              "name": "spec_min",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "规格下限"
            },
            {
              "name": "spec_max",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "规格上限"
            },
            {
              "name": "sample_size",
              "type": "INTEGER",
              "nullable": true,
              "note": "抽样数量"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "计划状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "product_code",
            "operation_no",
            "status"
          ],
          "states": [
            "DRAFT",
            "RELEASED",
            "OBSOLETE"
          ],
          "transitions": {
            "DRAFT": [
              "RELEASED"
            ],
            "RELEASED": [
              "OBSOLETE"
            ],
            "OBSOLETE": []
          }
        },
        {
          "schema": "m5",
          "code": "M5",
          "domain": "质量与实验室",
          "port": 21005,
          "table": "m5.qms_defect",
          "key": "defect_no",
          "comment": "缺陷与不合格品处置（M5-01）",
          "columns": [
            {
              "name": "defect_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "缺陷记录号"
            },
            {
              "name": "batch_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "批次号"
            },
            {
              "name": "defect_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "缺陷代码"
            },
            {
              "name": "severity",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "严重度"
            },
            {
              "name": "qty",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "不良数量"
            },
            {
              "name": "disposition",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "处置结论"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "batch_no",
            "defect_code",
            "disposition"
          ],
          "states": [
            "PENDING",
            "REWORK",
            "SCRAP",
            "CONCESSION"
          ],
          "transitions": {
            "PENDING": [
              "REWORK",
              "SCRAP",
              "CONCESSION"
            ],
            "REWORK": [
              "SCRAP"
            ],
            "SCRAP": [],
            "CONCESSION": []
          }
        },
        {
          "schema": "m5",
          "code": "M5",
          "domain": "质量与实验室",
          "port": 21005,
          "table": "m5.qms_capa",
          "key": "capa_no",
          "comment": "8D / CAPA 纠正预防措施闭环（M5-01）",
          "columns": [
            {
              "name": "capa_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "CAPA 编号"
            },
            {
              "name": "source_defect_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "来源缺陷号"
            },
            {
              "name": "root_cause",
              "type": "TEXT",
              "nullable": true,
              "note": "根因分析"
            },
            {
              "name": "action_plan",
              "type": "TEXT",
              "nullable": true,
              "note": "纠正措施"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "闭环状态"
            },
            {
              "name": "due_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "关闭期限"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "source_defect_no",
            "status",
            "due_at"
          ],
          "states": [
            "OPEN",
            "CONTAINED",
            "VERIFIED",
            "CLOSED"
          ],
          "transitions": {
            "OPEN": [
              "CONTAINED"
            ],
            "CONTAINED": [
              "VERIFIED"
            ],
            "VERIFIED": [
              "CLOSED"
            ],
            "CLOSED": []
          }
        }
      ]
    },
    {
      "schema": "m6",
      "code": "M6",
      "name": "设备资产与能源",
      "port": 21006,
      "owner_role": "设备部 / 能源管理",
      "api": "/api/domain-m6",
      "system_count": 11,
      "p0": [
        "M6-02",
        "M6-04"
      ],
      "systems": [
        {
          "id": "M6-01",
          "name": "企业资产管理",
          "priority": "P1",
          "abbr": "EAM"
        },
        {
          "id": "M6-02",
          "name": "设备维护管理",
          "priority": "P0",
          "abbr": "CMMS"
        },
        {
          "id": "M6-03",
          "name": "TPM点检与自主保养",
          "priority": "P1",
          "abbr": "TPM"
        },
        {
          "id": "M6-04",
          "name": "设备联网与数据采集",
          "priority": "P0",
          "abbr": "MDC/DNC"
        },
        {
          "id": "M6-05",
          "name": "预测性维护与设备健康管理",
          "priority": "P1",
          "abbr": "PHM"
        },
        {
          "id": "M6-06",
          "name": "备件管理与库存优化",
          "priority": "P1",
          "abbr": "Spare Parts"
        },
        {
          "id": "M6-07",
          "name": "能源管理系统",
          "priority": "P1",
          "abbr": "EMS"
        },
        {
          "id": "M6-08",
          "name": "能源计量与分项采集",
          "priority": "P1",
          "abbr": "Metering"
        },
        {
          "id": "M6-09",
          "name": "碳管理与产品碳足迹",
          "priority": "P1",
          "abbr": "Carbon/PCF"
        },
        {
          "id": "M6-10",
          "name": "特种设备与安全设施管理",
          "priority": "P2",
          "abbr": "Special Equipment"
        },
        {
          "id": "M6-11",
          "name": "设备可靠性分析",
          "priority": "P2",
          "abbr": "RAM/MTBF"
        }
      ],
      "tables": [
        {
          "schema": "m6",
          "code": "M6",
          "domain": "设备资产与能源",
          "port": 21006,
          "table": "m6.eam_asset",
          "key": "asset_code",
          "comment": "设备资产台账（M6-02）",
          "columns": [
            {
              "name": "asset_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "设备编码"
            },
            {
              "name": "asset_name",
              "type": "VARCHAR(128)",
              "nullable": true,
              "note": "设备名称"
            },
            {
              "name": "asset_type",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "设备类型"
            },
            {
              "name": "line_code",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "所属产线"
            },
            {
              "name": "install_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "安装时间"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "设备状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "asset_type",
            "line_code",
            "status"
          ],
          "states": [
            "ACTIVE",
            "MAINTENANCE",
            "IDLE",
            "RETIRED"
          ],
          "transitions": {
            "ACTIVE": [
              "MAINTENANCE",
              "IDLE",
              "RETIRED"
            ],
            "MAINTENANCE": [
              "ACTIVE",
              "RETIRED"
            ],
            "IDLE": [
              "ACTIVE",
              "RETIRED"
            ],
            "RETIRED": []
          }
        },
        {
          "schema": "m6",
          "code": "M6",
          "domain": "设备资产与能源",
          "port": 21006,
          "table": "m6.eam_maintenance_order",
          "key": "mo_no",
          "comment": "设备维保工单与停机归因（M6-02）",
          "columns": [
            {
              "name": "mo_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "维保工单号"
            },
            {
              "name": "asset_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "设备编码"
            },
            {
              "name": "mo_type",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "点检/保养/维修"
            },
            {
              "name": "downtime_code",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "停机代码（OEE 归因）"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "工单状态"
            },
            {
              "name": "planned_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "计划执行时间"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "asset_code",
            "status",
            "planned_at"
          ],
          "states": [
            "CREATED",
            "SCHEDULED",
            "IN_PROGRESS",
            "DONE",
            "CANCELLED"
          ],
          "transitions": {
            "CREATED": [
              "SCHEDULED",
              "CANCELLED"
            ],
            "SCHEDULED": [
              "IN_PROGRESS",
              "CANCELLED"
            ],
            "IN_PROGRESS": [
              "DONE"
            ],
            "DONE": [],
            "CANCELLED": []
          }
        },
        {
          "schema": "m6",
          "code": "M6",
          "domain": "设备资产与能源",
          "port": 21006,
          "table": "m6.eam_energy_meter",
          "key": "meter_no",
          "comment": "能源计量读数（M6-04）",
          "columns": [
            {
              "name": "meter_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "计量记录号"
            },
            {
              "name": "asset_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "设备编码"
            },
            {
              "name": "energy_type",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "电/气/汽/水"
            },
            {
              "name": "uom",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "计量单位"
            },
            {
              "name": "reading_num",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "读数"
            },
            {
              "name": "measured_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "采集时间"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "asset_code",
            "energy_type",
            "measured_at"
          ],
          "states": [],
          "transitions": {}
        }
      ]
    },
    {
      "schema": "m7",
      "code": "M7",
      "name": "工业数据与集成底座",
      "port": 21007,
      "owner_role": "数据治理部 / 平台工程",
      "api": "/api/domain-m7",
      "system_count": 15,
      "p0": [
        "M7-01",
        "M7-02",
        "M7-03",
        "M7-09",
        "M7-10"
      ],
      "systems": [
        {
          "id": "M7-01",
          "name": "监控与数据采集系统",
          "priority": "P0",
          "abbr": "SCADA"
        },
        {
          "id": "M7-02",
          "name": "集散控制系统",
          "priority": "P0",
          "abbr": "DCS"
        },
        {
          "id": "M7-03",
          "name": "可编程逻辑控制器",
          "priority": "P0",
          "abbr": "PLC"
        },
        {
          "id": "M7-04",
          "name": "人机界面与操作站",
          "priority": "P1",
          "abbr": "HMI"
        },
        {
          "id": "M7-05",
          "name": "边缘网关与协议转换",
          "priority": "P1",
          "abbr": "Edge Gateway"
        },
        {
          "id": "M7-06",
          "name": "工业时序数据库",
          "priority": "P1",
          "abbr": "Historian"
        },
        {
          "id": "M7-07",
          "name": "工业互联网平台",
          "priority": "P1",
          "abbr": "IIoT"
        },
        {
          "id": "M7-08",
          "name": "制造数据中台与工业数据湖",
          "priority": "P1",
          "abbr": "Data Platform"
        },
        {
          "id": "M7-09",
          "name": "主数据管理",
          "priority": "P0",
          "abbr": "MDM"
        },
        {
          "id": "M7-10",
          "name": "ESB与API集成平台",
          "priority": "P0",
          "abbr": "Integration"
        },
        {
          "id": "M7-11",
          "name": "指标平台与经营分析",
          "priority": "P1",
          "abbr": "BI/KPI"
        },
        {
          "id": "M7-12",
          "name": "数据治理与数据质量",
          "priority": "P1",
          "abbr": "Data Governance"
        },
        {
          "id": "M7-13",
          "name": "OPC UA信息模型与语义建模",
          "priority": "P2",
          "abbr": "Information Model"
        },
        {
          "id": "M7-14",
          "name": "工业互联网标识解析",
          "priority": "P2",
          "abbr": "Identifier Resolution"
        },
        {
          "id": "M7-15",
          "name": "云边协同与边缘容器平台",
          "priority": "P2",
          "abbr": "Edge Cloud"
        }
      ],
      "tables": [
        {
          "schema": "m7",
          "code": "M7",
          "domain": "工业数据与集成底座",
          "port": 21007,
          "table": "m7.iot_tag",
          "key": "tag_code",
          "comment": "采集测点字典（M7-01/M6-04）",
          "columns": [
            {
              "name": "tag_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "测点编码"
            },
            {
              "name": "asset_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "设备编码"
            },
            {
              "name": "metric_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "指标编码"
            },
            {
              "name": "protocol",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "OPC UA/MQTT/Modbus"
            },
            {
              "name": "uom",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "单位"
            },
            {
              "name": "sample_interval_ms",
              "type": "INTEGER",
              "nullable": true,
              "note": "采样周期毫秒"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "测点状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "asset_code",
            "metric_code",
            "status"
          ],
          "states": [
            "ACTIVE",
            "DISABLED"
          ],
          "transitions": {
            "ACTIVE": [
              "DISABLED"
            ],
            "DISABLED": [
              "ACTIVE"
            ]
          }
        },
        {
          "schema": "m7",
          "code": "M7",
          "domain": "工业数据与集成底座",
          "port": 21007,
          "table": "m7.esb_route",
          "key": "route_no",
          "comment": "集成路由与契约绑定（M7-10）",
          "columns": [
            {
              "name": "route_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "路由编号"
            },
            {
              "name": "contract_id",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "IF 契约号"
            },
            {
              "name": "source_system",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "源系统"
            },
            {
              "name": "target_system",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "目标系统"
            },
            {
              "name": "mode",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "SYNC/ASYNC/EVENT"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "路由状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "contract_id",
            "status"
          ],
          "states": [
            "DRAFT",
            "ACTIVE",
            "PAUSED",
            "RETIRED"
          ],
          "transitions": {
            "DRAFT": [
              "ACTIVE"
            ],
            "ACTIVE": [
              "PAUSED",
              "RETIRED"
            ],
            "PAUSED": [
              "ACTIVE",
              "RETIRED"
            ],
            "RETIRED": []
          }
        },
        {
          "schema": "m7",
          "code": "M7",
          "domain": "工业数据与集成底座",
          "port": 21007,
          "table": "m7.md_quality_rule",
          "key": "rule_no",
          "comment": "主数据质量规则（M7-09）",
          "columns": [
            {
              "name": "rule_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "规则编号"
            },
            {
              "name": "object_name",
              "type": "VARCHAR(128)",
              "nullable": true,
              "note": "数据对象"
            },
            {
              "name": "field_name",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "字段"
            },
            {
              "name": "rule_type",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "非空/唯一/枚举/正则"
            },
            {
              "name": "severity",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "blocker/warning"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "规则状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "object_name",
            "severity",
            "status"
          ],
          "states": [
            "ACTIVE",
            "DISABLED"
          ],
          "transitions": {
            "ACTIVE": [
              "DISABLED"
            ],
            "DISABLED": [
              "ACTIVE"
            ]
          }
        }
      ]
    },
    {
      "schema": "m8",
      "code": "M8",
      "name": "智能应用与工业AI",
      "port": 21008,
      "owner_role": "数字化创新部 / 数据科学",
      "api": "/api/domain-m8",
      "system_count": 13,
      "p0": [],
      "systems": [
        {
          "id": "M8-01",
          "name": "机器视觉与AI质检",
          "priority": "P1",
          "abbr": "AI Vision"
        },
        {
          "id": "M8-02",
          "name": "运筹优化排程引擎",
          "priority": "P2",
          "abbr": "OR Scheduling"
        },
        {
          "id": "M8-03",
          "name": "工艺参数推荐与质量预测",
          "priority": "P2",
          "abbr": "Quality Prediction"
        },
        {
          "id": "M8-04",
          "name": "工业大模型与知识助手",
          "priority": "P1",
          "abbr": "Industrial LLM"
        },
        {
          "id": "M8-05",
          "name": "工业数字孪生平台",
          "priority": "P1",
          "abbr": "Digital Twin"
        },
        {
          "id": "M8-06",
          "name": "AR远程运维与作业辅助",
          "priority": "P2",
          "abbr": "AR"
        },
        {
          "id": "M8-07",
          "name": "流程自动化机器人",
          "priority": "P1",
          "abbr": "RPA"
        },
        {
          "id": "M8-08",
          "name": "低代码开发平台",
          "priority": "P2",
          "abbr": "Low-Code"
        },
        {
          "id": "M8-09",
          "name": "智能巡检",
          "priority": "P2",
          "abbr": "Inspection Robot"
        },
        {
          "id": "M8-10",
          "name": "AI节能优化",
          "priority": "P2",
          "abbr": "AI Energy Saving"
        },
        {
          "id": "M8-11",
          "name": "智能报价与成本估算",
          "priority": "P2",
          "abbr": "Cost Estimation"
        },
        {
          "id": "M8-12",
          "name": "工业算法平台与MLOps",
          "priority": "P2",
          "abbr": "MLOps"
        },
        {
          "id": "M8-13",
          "name": "VR安全与操作培训",
          "priority": "P2",
          "abbr": "VR Training"
        }
      ],
      "tables": [
        {
          "schema": "m8",
          "code": "M8",
          "domain": "智能应用与工业AI",
          "port": 21008,
          "table": "m8.ai_model_registry",
          "key": "model_no",
          "comment": "工业 AI 模型登记与版本（M8）",
          "columns": [
            {
              "name": "model_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "模型编号"
            },
            {
              "name": "model_type",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "预测/视觉/异常检测"
            },
            {
              "name": "domain_code",
              "type": "VARCHAR(8)",
              "nullable": true,
              "note": "应用业务域"
            },
            {
              "name": "model_version",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "模型版本"
            },
            {
              "name": "accuracy_num",
              "type": "NUMERIC(8,5)",
              "nullable": true,
              "note": "离线评估准确率"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "模型状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "domain_code",
            "status"
          ],
          "states": [
            "DRAFT",
            "VALIDATED",
            "DEPLOYED",
            "RETIRED"
          ],
          "transitions": {
            "DRAFT": [
              "VALIDATED"
            ],
            "VALIDATED": [
              "DEPLOYED"
            ],
            "DEPLOYED": [
              "RETIRED"
            ],
            "RETIRED": []
          }
        },
        {
          "schema": "m8",
          "code": "M8",
          "domain": "智能应用与工业AI",
          "port": 21008,
          "table": "m8.ai_inference_log",
          "key": "inference_no",
          "comment": "模型推理调用日志",
          "columns": [
            {
              "name": "inference_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "推理编号"
            },
            {
              "name": "model_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "模型编号"
            },
            {
              "name": "input_ref",
              "type": "VARCHAR(128)",
              "nullable": true,
              "note": "输入引用"
            },
            {
              "name": "output_ref",
              "type": "VARCHAR(128)",
              "nullable": true,
              "note": "输出引用"
            },
            {
              "name": "latency_ms",
              "type": "INTEGER",
              "nullable": true,
              "note": "推理耗时"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "调用状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "model_no",
            "status"
          ],
          "states": [
            "OK",
            "DEGRADED",
            "FAILED"
          ],
          "transitions": {
            "OK": [
              "DEGRADED",
              "FAILED"
            ],
            "DEGRADED": [
              "OK",
              "FAILED"
            ],
            "FAILED": [
              "OK"
            ]
          }
        },
        {
          "schema": "m8",
          "code": "M8",
          "domain": "智能应用与工业AI",
          "port": 21008,
          "table": "m8.ai_anomaly_alert",
          "key": "alert_no",
          "comment": "AI 异常与质量预警",
          "columns": [
            {
              "name": "alert_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "告警编号"
            },
            {
              "name": "model_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "模型编号"
            },
            {
              "name": "asset_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "关联设备"
            },
            {
              "name": "severity",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "P1/P2/P3"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "处置状态"
            },
            {
              "name": "detected_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "检出时间"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "model_no",
            "severity",
            "status"
          ],
          "states": [
            "OPEN",
            "ACKED",
            "RESOLVED",
            "FALSE_POSITIVE"
          ],
          "transitions": {
            "OPEN": [
              "ACKED",
              "FALSE_POSITIVE"
            ],
            "ACKED": [
              "RESOLVED",
              "FALSE_POSITIVE"
            ],
            "RESOLVED": [],
            "FALSE_POSITIVE": []
          }
        }
      ]
    },
    {
      "schema": "m9",
      "code": "M9",
      "name": "工厂基础设施与OT安全",
      "port": 21009,
      "owner_role": "信息安全部 / OT 运维",
      "api": "/api/domain-m9",
      "system_count": 15,
      "p0": [
        "M9-01"
      ],
      "systems": [
        {
          "id": "M9-01",
          "name": "工业网络安全与工控防火墙",
          "priority": "P0",
          "abbr": "OT Security"
        },
        {
          "id": "M9-02",
          "name": "工业网络与TSN",
          "priority": "P1",
          "abbr": "Industrial Network"
        },
        {
          "id": "M9-03",
          "name": "OT资产测绘与漏洞管理",
          "priority": "P1",
          "abbr": "OT Asset Visibility"
        },
        {
          "id": "M9-04",
          "name": "网络安全等保合规与审计",
          "priority": "P1",
          "abbr": "Compliance/Audit"
        },
        {
          "id": "M9-05",
          "name": "统一身份认证与权限管理",
          "priority": "P1",
          "abbr": "IAM/SSO"
        },
        {
          "id": "M9-06",
          "name": "视频监控与智能安防",
          "priority": "P1",
          "abbr": "CCTV"
        },
        {
          "id": "M9-07",
          "name": "门禁与人员定位",
          "priority": "P1",
          "abbr": "Access/RTLS"
        },
        {
          "id": "M9-08",
          "name": "消防与应急指挥",
          "priority": "P2",
          "abbr": "Fire & Emergency"
        },
        {
          "id": "M9-09",
          "name": "环保在线监测",
          "priority": "P1",
          "abbr": "CEMS/VOCs"
        },
        {
          "id": "M9-10",
          "name": "危化品与重大危险源管理",
          "priority": "P1",
          "abbr": "Hazmat"
        },
        {
          "id": "M9-11",
          "name": "安全生产双控与作业许可",
          "priority": "P1",
          "abbr": "EHS"
        },
        {
          "id": "M9-12",
          "name": "职业健康管理",
          "priority": "P2",
          "abbr": "Occupational Health"
        },
        {
          "id": "M9-13",
          "name": "访客与车辆管理",
          "priority": "P2",
          "abbr": "Visitor/Vehicle"
        },
        {
          "id": "M9-14",
          "name": "数据中心与容灾",
          "priority": "P1",
          "abbr": "Data Center/DR"
        },
        {
          "id": "M9-15",
          "name": "5G专网与工业无线",
          "priority": "P2",
          "abbr": "5G/Wireless"
        }
      ],
      "tables": [
        {
          "schema": "m9",
          "code": "M9",
          "domain": "工厂基础设施与OT安全",
          "port": 21009,
          "table": "m9.ot_asset",
          "key": "ot_asset_code",
          "comment": "OT 资产清单与分区（M9-01）",
          "columns": [
            {
              "name": "ot_asset_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "OT 资产编码"
            },
            {
              "name": "asset_name",
              "type": "VARCHAR(128)",
              "nullable": true,
              "note": "资产名称"
            },
            {
              "name": "zone_code",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "安全分区"
            },
            {
              "name": "vendor",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "厂商"
            },
            {
              "name": "firmware_ver",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "固件版本"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "资产状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "zone_code",
            "status"
          ],
          "states": [
            "ACTIVE",
            "ISOLATED",
            "RETIRED"
          ],
          "transitions": {
            "ACTIVE": [
              "ISOLATED",
              "RETIRED"
            ],
            "ISOLATED": [
              "ACTIVE",
              "RETIRED"
            ],
            "RETIRED": []
          }
        },
        {
          "schema": "m9",
          "code": "M9",
          "domain": "工厂基础设施与OT安全",
          "port": 21009,
          "table": "m9.ot_firewall_rule",
          "key": "rule_no",
          "comment": "跨区白名单策略（M9-01，infra/network-zones）",
          "columns": [
            {
              "name": "rule_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "策略编号"
            },
            {
              "name": "src_zone",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "源安全区"
            },
            {
              "name": "dst_zone",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "目标安全区"
            },
            {
              "name": "protocol",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "协议"
            },
            {
              "name": "port_num",
              "type": "INTEGER",
              "nullable": true,
              "note": "端口"
            },
            {
              "name": "action",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "ALLOW/DENY"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "策略状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "src_zone",
            "dst_zone",
            "status"
          ],
          "states": [
            "DRAFT",
            "ACTIVE",
            "DISABLED"
          ],
          "transitions": {
            "DRAFT": [
              "ACTIVE"
            ],
            "ACTIVE": [
              "DISABLED"
            ],
            "DISABLED": [
              "ACTIVE"
            ]
          }
        },
        {
          "schema": "m9",
          "code": "M9",
          "domain": "工厂基础设施与OT安全",
          "port": 21009,
          "table": "m9.ot_security_incident",
          "key": "incident_no",
          "comment": "OT 安全事件与取证（M9-01）",
          "columns": [
            {
              "name": "incident_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "事件编号"
            },
            {
              "name": "ot_asset_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "涉及资产"
            },
            {
              "name": "severity",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "严重级别"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "处置状态"
            },
            {
              "name": "detected_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "发现时间"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "ot_asset_code",
            "severity",
            "status"
          ],
          "states": [
            "DETECTED",
            "CONTAINED",
            "ERADICATED",
            "CLOSED"
          ],
          "transitions": {
            "DETECTED": [
              "CONTAINED"
            ],
            "CONTAINED": [
              "ERADICATED"
            ],
            "ERADICATED": [
              "CLOSED"
            ],
            "CLOSED": []
          }
        }
      ]
    },
    {
      "schema": "m10",
      "code": "M10",
      "name": "运营管理与财经人力",
      "port": 21010,
      "owner_role": "财务部 / 人力资源部",
      "api": "/api/domain-m10",
      "system_count": 15,
      "p0": [
        "M10-01"
      ],
      "systems": [
        {
          "id": "M10-01",
          "name": "财务共享与总账",
          "priority": "P0",
          "abbr": "Finance/GL"
        },
        {
          "id": "M10-02",
          "name": "管理会计与成本核算",
          "priority": "P1",
          "abbr": "Cost Accounting"
        },
        {
          "id": "M10-03",
          "name": "全面预算管理",
          "priority": "P1",
          "abbr": "Budgeting"
        },
        {
          "id": "M10-04",
          "name": "资金管理与司库",
          "priority": "P1",
          "abbr": "Treasury"
        },
        {
          "id": "M10-05",
          "name": "费用报销与费控",
          "priority": "P1",
          "abbr": "Expense"
        },
        {
          "id": "M10-06",
          "name": "税务管理与电子发票",
          "priority": "P1",
          "abbr": "Tax"
        },
        {
          "id": "M10-07",
          "name": "人力资源管理",
          "priority": "P1",
          "abbr": "HRM"
        },
        {
          "id": "M10-08",
          "name": "薪酬与绩效管理",
          "priority": "P1",
          "abbr": "Payroll/Performance"
        },
        {
          "id": "M10-09",
          "name": "协同办公与流程审批",
          "priority": "P1",
          "abbr": "OA/BPM"
        },
        {
          "id": "M10-10",
          "name": "合同管理",
          "priority": "P2",
          "abbr": "CLM"
        },
        {
          "id": "M10-11",
          "name": "内控与审计管理",
          "priority": "P2",
          "abbr": "Internal Control"
        },
        {
          "id": "M10-12",
          "name": "项目组合与投资管理",
          "priority": "P2",
          "abbr": "PPM"
        },
        {
          "id": "M10-13",
          "name": "固定资产管理",
          "priority": "P1",
          "abbr": "Fixed Assets"
        },
        {
          "id": "M10-14",
          "name": "企业绩效管理与合并报表",
          "priority": "P2",
          "abbr": "EPM"
        },
        {
          "id": "M10-15",
          "name": "企业知识库与文档协同",
          "priority": "P2",
          "abbr": "Knowledge Base"
        }
      ],
      "tables": [
        {
          "schema": "m10",
          "code": "M10",
          "domain": "运营管理与财经人力",
          "port": 21010,
          "table": "m10.fin_voucher",
          "key": "voucher_no",
          "comment": "财务凭证（M10-01）",
          "columns": [
            {
              "name": "voucher_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "凭证号"
            },
            {
              "name": "voucher_type",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "收/付/转"
            },
            {
              "name": "period",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "会计期间"
            },
            {
              "name": "debit_amt",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "借方金额"
            },
            {
              "name": "credit_amt",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "贷方金额"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "凭证状态"
            },
            {
              "name": "posted_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "过账时间"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "period",
            "status"
          ],
          "states": [
            "DRAFT",
            "POSTED",
            "VOID"
          ],
          "transitions": {
            "DRAFT": [
              "POSTED",
              "VOID"
            ],
            "POSTED": [],
            "VOID": []
          }
        },
        {
          "schema": "m10",
          "code": "M10",
          "domain": "运营管理与财经人力",
          "port": 21010,
          "table": "m10.fin_cost_object",
          "key": "cost_no",
          "comment": "工单/产品成本对象（M10-01，CH-06）",
          "columns": [
            {
              "name": "cost_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "成本记录号"
            },
            {
              "name": "work_order_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "工单号"
            },
            {
              "name": "cost_type",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "料/工/费"
            },
            {
              "name": "amount_num",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "金额"
            },
            {
              "name": "uom",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "币种"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "归集状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "work_order_no",
            "cost_type",
            "status"
          ],
          "states": [
            "OPEN",
            "SETTLED",
            "ADJUSTED"
          ],
          "transitions": {
            "OPEN": [
              "SETTLED"
            ],
            "SETTLED": [
              "ADJUSTED"
            ],
            "ADJUSTED": []
          }
        },
        {
          "schema": "m10",
          "code": "M10",
          "domain": "运营管理与财经人力",
          "port": 21010,
          "table": "m10.fin_ar_ap",
          "key": "bill_no",
          "comment": "应收应付单据",
          "columns": [
            {
              "name": "bill_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "单据号"
            },
            {
              "name": "bill_type",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "AR/AP"
            },
            {
              "name": "partner_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "往来单位"
            },
            {
              "name": "amount_num",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "金额"
            },
            {
              "name": "due_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "到期日"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "结算状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "bill_type",
            "partner_code",
            "status"
          ],
          "states": [
            "OPEN",
            "PARTIAL",
            "SETTLED",
            "OVERDUE"
          ],
          "transitions": {
            "OPEN": [
              "PARTIAL",
              "SETTLED",
              "OVERDUE"
            ],
            "PARTIAL": [
              "SETTLED",
              "OVERDUE"
            ],
            "OVERDUE": [
              "PARTIAL",
              "SETTLED"
            ],
            "SETTLED": []
          }
        },
        {
          "schema": "m10",
          "code": "M10",
          "domain": "运营管理与财经人力",
          "port": 21010,
          "table": "m10.hr_shift_roster",
          "key": "roster_no",
          "comment": "产线班次与角色排班",
          "columns": [
            {
              "name": "roster_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "排班编号"
            },
            {
              "name": "line_code",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "产线"
            },
            {
              "name": "shift_code",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "班次"
            },
            {
              "name": "role_code",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "岗位角色"
            },
            {
              "name": "effective_date",
              "type": "DATE",
              "nullable": true,
              "note": "生效日期"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "发布状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "line_code",
            "effective_date",
            "status"
          ],
          "states": [
            "DRAFT",
            "PUBLISHED",
            "CLOSED"
          ],
          "transitions": {
            "DRAFT": [
              "PUBLISHED"
            ],
            "PUBLISHED": [
              "CLOSED"
            ],
            "CLOSED": []
          }
        }
      ]
    },
    {
      "schema": "m11",
      "code": "M11",
      "name": "营销客户与售后服务",
      "port": 21011,
      "owner_role": "销售部 / 客户服务中心",
      "api": "/api/domain-m11",
      "system_count": 12,
      "p0": [],
      "systems": [
        {
          "id": "M11-01",
          "name": "客户关系管理",
          "priority": "P1",
          "abbr": "CRM"
        },
        {
          "id": "M11-02",
          "name": "经销商管理",
          "priority": "P1",
          "abbr": "DMS"
        },
        {
          "id": "M11-03",
          "name": "配置报价",
          "priority": "P1",
          "abbr": "CPQ"
        },
        {
          "id": "M11-04",
          "name": "客户门户与自助服务",
          "priority": "P1",
          "abbr": "Customer Portal"
        },
        {
          "id": "M11-05",
          "name": "售后服务与维修工单",
          "priority": "P1",
          "abbr": "Field Service"
        },
        {
          "id": "M11-06",
          "name": "备件服务与配件目录",
          "priority": "P1",
          "abbr": "Parts Catalog"
        },
        {
          "id": "M11-07",
          "name": "保修索赔管理",
          "priority": "P1",
          "abbr": "Warranty"
        },
        {
          "id": "M11-08",
          "name": "呼叫中心与智能客服",
          "priority": "P2",
          "abbr": "Contact Center"
        },
        {
          "id": "M11-09",
          "name": "远程运维与设备联网服务",
          "priority": "P1",
          "abbr": "Remote Service"
        },
        {
          "id": "M11-10",
          "name": "B2B渠道订货平台",
          "priority": "P2",
          "abbr": "B2B Ordering"
        },
        {
          "id": "M11-11",
          "name": "客户质量与满意度管理",
          "priority": "P2",
          "abbr": "VOC/Complaints"
        },
        {
          "id": "M11-12",
          "name": "产品防伪溯源平台",
          "priority": "P2",
          "abbr": "Anti-counterfeit/Trace"
        }
      ],
      "tables": [
        {
          "schema": "m11",
          "code": "M11",
          "domain": "营销客户与售后服务",
          "port": 21011,
          "table": "m11.crm_customer_order",
          "key": "sales_no",
          "comment": "销售订单（M11）",
          "columns": [
            {
              "name": "sales_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "销售订单号"
            },
            {
              "name": "customer_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "客户编码"
            },
            {
              "name": "product_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "产品编码"
            },
            {
              "name": "qty",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "订购数量"
            },
            {
              "name": "promised_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "承诺交期"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "订单状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "customer_code",
            "product_code",
            "status"
          ],
          "states": [
            "CREATED",
            "CONFIRMED",
            "SHIPPED",
            "CLOSED",
            "CANCELLED"
          ],
          "transitions": {
            "CREATED": [
              "CONFIRMED",
              "CANCELLED"
            ],
            "CONFIRMED": [
              "SHIPPED",
              "CANCELLED"
            ],
            "SHIPPED": [
              "CLOSED"
            ],
            "CLOSED": [],
            "CANCELLED": []
          }
        },
        {
          "schema": "m11",
          "code": "M11",
          "domain": "营销客户与售后服务",
          "port": 21011,
          "table": "m11.crm_shipment",
          "key": "shipment_no",
          "comment": "成品发运单（M11/M4）",
          "columns": [
            {
              "name": "shipment_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "发运单号"
            },
            {
              "name": "sales_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "销售订单号"
            },
            {
              "name": "batch_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "发运批次"
            },
            {
              "name": "qty",
              "type": "NUMERIC(18,6)",
              "nullable": true,
              "note": "发运数量"
            },
            {
              "name": "carrier",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "承运方"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "发运状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "sales_no",
            "batch_no",
            "status"
          ],
          "states": [
            "PLANNED",
            "LOADED",
            "IN_TRANSIT",
            "DELIVERED"
          ],
          "transitions": {
            "PLANNED": [
              "LOADED"
            ],
            "LOADED": [
              "IN_TRANSIT"
            ],
            "IN_TRANSIT": [
              "DELIVERED"
            ],
            "DELIVERED": []
          }
        },
        {
          "schema": "m11",
          "code": "M11",
          "domain": "营销客户与售后服务",
          "port": 21011,
          "table": "m11.crm_service_ticket",
          "key": "ticket_no",
          "comment": "售后质量工单与召回线索（M11/M5，CH-08）",
          "columns": [
            {
              "name": "ticket_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "售后单号"
            },
            {
              "name": "customer_code",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "客户编码"
            },
            {
              "name": "serial_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "序列号/批次"
            },
            {
              "name": "issue_type",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "问题类型"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "处理状态"
            },
            {
              "name": "opened_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "开单时间"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "customer_code",
            "serial_no",
            "status"
          ],
          "states": [
            "OPEN",
            "ASSIGNED",
            "IN_PROGRESS",
            "CLOSED"
          ],
          "transitions": {
            "OPEN": [
              "ASSIGNED"
            ],
            "ASSIGNED": [
              "IN_PROGRESS"
            ],
            "IN_PROGRESS": [
              "CLOSED"
            ],
            "CLOSED": []
          }
        }
      ]
    },
    {
      "schema": "m12",
      "code": "M12",
      "name": "行业专用与转型治理",
      "port": 21012,
      "owner_role": "集团数字化转型办公室",
      "api": "/api/domain-m12",
      "system_count": 17,
      "p0": [],
      "systems": [
        {
          "id": "M12-01",
          "name": "半导体制造执行系统",
          "priority": "P2",
          "abbr": "Semi MES"
        },
        {
          "id": "M12-02",
          "name": "设备自动化程序",
          "priority": "P2",
          "abbr": "EAP"
        },
        {
          "id": "M12-03",
          "name": "良率管理与分析",
          "priority": "P2",
          "abbr": "YMS"
        },
        {
          "id": "M12-04",
          "name": "先进过程控制",
          "priority": "P2",
          "abbr": "APC（半导体）"
        },
        {
          "id": "M12-05",
          "name": "故障检测与分类",
          "priority": "P2",
          "abbr": "FDC"
        },
        {
          "id": "M12-06",
          "name": "SMT贴片制程管控",
          "priority": "P2",
          "abbr": "SMT/IPC-CFX"
        },
        {
          "id": "M12-07",
          "name": "锂电池制造执行系统",
          "priority": "P2",
          "abbr": "Li-ion MES"
        },
        {
          "id": "M12-08",
          "name": "制药MES与电子批记录",
          "priority": "P2",
          "abbr": "Pharma MES/EBR"
        },
        {
          "id": "M12-09",
          "name": "食品饮料追溯与HACCP管理",
          "priority": "P2",
          "abbr": "Food Trace/HACCP"
        },
        {
          "id": "M12-10",
          "name": "冶金过程控制L2/L3",
          "priority": "P2",
          "abbr": "Metallurgy L2/L3"
        },
        {
          "id": "M12-11",
          "name": "化工先进过程控制与流程模拟",
          "priority": "P2",
          "abbr": "APC/Simulation"
        },
        {
          "id": "M12-12",
          "name": "ETO项目型制造管理",
          "priority": "P2",
          "abbr": "ETO/Project Mfg"
        },
        {
          "id": "M12-13",
          "name": "模具全生命周期管理",
          "priority": "P2",
          "abbr": "Mold Management"
        },
        {
          "id": "M12-14",
          "name": "增材制造管理平台",
          "priority": "P2",
          "abbr": "AM/3D Printing"
        },
        {
          "id": "M12-15",
          "name": "智能制造能力成熟度评估",
          "priority": "P1",
          "abbr": "CMMM"
        },
        {
          "id": "M12-16",
          "name": "数字化转型规划与项目治理",
          "priority": "P2",
          "abbr": "Digital Transformation"
        },
        {
          "id": "M12-17",
          "name": "两化融合与DCMM评估",
          "priority": "P2",
          "abbr": "Integration/DCMM"
        }
      ],
      "tables": [
        {
          "schema": "m12",
          "code": "M12",
          "domain": "行业专用与转型治理",
          "port": 21012,
          "table": "m12.gov_program",
          "key": "program_no",
          "comment": "数字化转型项目群（M12）",
          "columns": [
            {
              "name": "program_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "项目编号"
            },
            {
              "name": "program_name",
              "type": "VARCHAR(128)",
              "nullable": true,
              "note": "项目名称"
            },
            {
              "name": "sponsor_role",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "发起人角色"
            },
            {
              "name": "wave_code",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "Wave 批次"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "项目状态"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "wave_code",
            "status"
          ],
          "states": [
            "CHARTER",
            "PLANNING",
            "EXECUTING",
            "CLOSED"
          ],
          "transitions": {
            "CHARTER": [
              "PLANNING"
            ],
            "PLANNING": [
              "EXECUTING"
            ],
            "EXECUTING": [
              "CLOSED"
            ],
            "CLOSED": []
          }
        },
        {
          "schema": "m12",
          "code": "M12",
          "domain": "行业专用与转型治理",
          "port": 21012,
          "table": "m12.gov_milestone",
          "key": "milestone_no",
          "comment": "阶段门禁与验收里程碑（S00~S10）",
          "columns": [
            {
              "name": "milestone_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "里程碑号"
            },
            {
              "name": "program_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "所属项目"
            },
            {
              "name": "gate_code",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "门禁编码"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "评审状态"
            },
            {
              "name": "review_at",
              "type": "TIMESTAMPTZ",
              "nullable": true,
              "note": "评审时间"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "program_no",
            "gate_code",
            "status"
          ],
          "states": [
            "PENDING",
            "IN_REVIEW",
            "PASSED",
            "REJECTED"
          ],
          "transitions": {
            "PENDING": [
              "IN_REVIEW"
            ],
            "IN_REVIEW": [
              "PASSED",
              "REJECTED"
            ],
            "REJECTED": [
              "IN_REVIEW"
            ],
            "PASSED": []
          }
        },
        {
          "schema": "m12",
          "code": "M12",
          "domain": "行业专用与转型治理",
          "port": 21012,
          "table": "m12.gov_risk_issue",
          "key": "issue_no",
          "comment": "风险、阻塞与待办问题台账",
          "columns": [
            {
              "name": "issue_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "问题编号"
            },
            {
              "name": "program_no",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "所属项目"
            },
            {
              "name": "category",
              "type": "VARCHAR(32)",
              "nullable": true,
              "note": "范围/进度/数据/合规"
            },
            {
              "name": "severity",
              "type": "VARCHAR(16)",
              "nullable": true,
              "note": "P0/P1/P2"
            },
            {
              "name": "status",
              "type": "VARCHAR(24)",
              "nullable": true,
              "note": "处理状态"
            },
            {
              "name": "owner_role",
              "type": "VARCHAR(64)",
              "nullable": true,
              "note": "责任角色"
            }
          ],
          "common_columns": [
            "id",
            "plant_code",
            "created_at",
            "updated_at",
            "created_by",
            "version",
            "trace_id"
          ],
          "indexes": [
            "program_no",
            "severity",
            "status"
          ],
          "states": [
            "OPEN",
            "MITIGATING",
            "ESCALATED",
            "CLOSED"
          ],
          "transitions": {
            "OPEN": [
              "MITIGATING",
              "ESCALATED"
            ],
            "MITIGATING": [
              "ESCALATED",
              "CLOSED"
            ],
            "ESCALATED": [
              "MITIGATING",
              "CLOSED"
            ],
            "CLOSED": []
          }
        }
      ]
    }
  ]
};
