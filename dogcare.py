#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime, date

DATA_FILE = os.path.expanduser("~/.dogcare.json")
VET_TYPES = ["年检", "驱虫", "疫苗", "治疗", "美容"]


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"dogs": [], "next_id": 1}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def find_dog(data, dog_id):
    for dog in data["dogs"]:
        if dog["id"] == dog_id:
            return dog
    return None


def cmd_add(args):
    if args.weight is not None and not (1 <= args.weight <= 100):
        print("错误: 体重必须在 1 到 100 kg 之间")
        sys.exit(1)

    data = load_data()
    dog = {
        "id": data["next_id"],
        "name": args.name,
        "breed": args.breed,
        "birthday": args.birthday,
        "weight_history": [
            {"date": args.birthday, "weight": args.weight}
        ] if args.weight else []
    }
    data["dogs"].append(dog)
    data["next_id"] += 1
    save_data(data)
    print(f"已添加狗狗: {args.name} (ID: {dog['id']})")


def cmd_vet(args):
    if args.cost < 0:
        print("错误: 费用不能为负数")
        sys.exit(1)

    data = load_data()
    dog = find_dog(data, args.id)
    if not dog:
        print(f"错误: 找不到 ID 为 {args.id} 的狗狗")
        sys.exit(1)
    
    if "vet_records" not in dog:
        dog["vet_records"] = []
    
    record = {
        "date": args.date,
        "type": args.type,
        "cost": args.cost,
        "notes": args.notes or ""
    }
    dog["vet_records"].append(record)
    save_data(data)
    print(f"已为 {dog['name']} 添加 {args.type} 记录")


def cmd_weight_update(args):
    if not (1 <= args.weight <= 100):
        print("错误: 体重必须在 1 到 100 kg 之间")
        sys.exit(1)

    data = load_data()
    dog = find_dog(data, args.id)
    if not dog:
        print(f"错误: 找不到 ID 为 {args.id} 的狗狗")
        sys.exit(1)
    
    if "weight_history" not in dog:
        dog["weight_history"] = []
    
    dog["weight_history"].append({
        "date": args.date,
        "weight": args.weight
    })
    save_data(data)
    print(f"已更新 {dog['name']} 的体重: {args.weight} kg")


def cmd_remind(args):
    data = load_data()
    today = date.today()
    need_remind = []
    
    for dog in data["dogs"]:
        records = dog.get("vet_records", [])
        last_deworming = None
        last_vaccine = None
        
        for record in records:
            record_date = datetime.strptime(record["date"], "%Y-%m-%d").date()
            if record["type"] == "驱虫":
                if last_deworming is None or record_date > last_deworming:
                    last_deworming = record_date
            elif record["type"] == "疫苗":
                if last_vaccine is None or record_date > last_vaccine:
                    last_vaccine = record_date
        
        issues = []
        if last_deworming:
            days_deworming = (today - last_deworming).days
            if days_deworming > 90:
                issues.append(f"驱虫已超过 {days_deworming} 天")
        else:
            issues.append("无驱虫记录")
        
        if last_vaccine:
            days_vaccine = (today - last_vaccine).days
            if days_vaccine > 365:
                issues.append(f"疫苗已超过 {days_vaccine} 天")
        else:
            issues.append("无疫苗记录")
        
        if issues:
            need_remind.append((dog["id"], dog["name"], ", ".join(issues)))
    
    if need_remind:
        print("需要关注的狗狗:")
        for dog_id, name, issues in need_remind:
            print(f"  ID {dog_id} - {name}: {issues}")
    else:
        print("所有狗狗状态良好!")


def cmd_annual_cost(args):
    data = load_data()
    dog = find_dog(data, args.id)
    if not dog:
        print(f"错误: 找不到 ID 为 {args.id} 的狗狗")
        sys.exit(1)
    
    current_year = date.today().year
    total_fen = 0
    
    for record in dog.get("vet_records", []):
        record_year = datetime.strptime(record["date"], "%Y-%m-%d").year
        if record_year == current_year:
            total_fen += record["cost"]
    
    total_yuan = total_fen / 100
    print(f"{dog['name']} 今年的就医总花费: {total_yuan:.2f} 元")


def main():
    parser = argparse.ArgumentParser(description="狗狗健康管理工具")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    add_parser = subparsers.add_parser("add", help="添加狗狗")
    add_parser.add_argument("name", help="狗狗名字")
    add_parser.add_argument("--breed", required=True, help="品种")
    add_parser.add_argument("--birthday", required=True, help="生日 (YYYY-MM-DD)")
    add_parser.add_argument("--weight", type=float, help="体重 (kg)")
    
    vet_parser = subparsers.add_parser("vet", help="添加就医记录")
    vet_parser.add_argument("id", type=int, help="狗狗ID")
    vet_parser.add_argument("--date", required=True, help="日期 (YYYY-MM-DD)")
    vet_parser.add_argument("--type", required=True, choices=VET_TYPES, help=f"类型: {'/'.join(VET_TYPES)}")
    vet_parser.add_argument("--cost", type=int, required=True, help="费用 (分)")
    vet_parser.add_argument("--notes", help="备注")
    
    weight_parser = subparsers.add_parser("weight-update", help="更新体重")
    weight_parser.add_argument("id", type=int, help="狗狗ID")
    weight_parser.add_argument("--date", required=True, help="日期 (YYYY-MM-DD)")
    weight_parser.add_argument("--weight", type=float, required=True, help="体重 (kg)")
    
    subparsers.add_parser("remind", help="显示需要提醒的狗狗")
    
    cost_parser = subparsers.add_parser("annual-cost", help="计算今年就医总花费")
    cost_parser.add_argument("id", type=int, help="狗狗ID")
    
    args = parser.parse_args()
    
    if args.command == "add":
        cmd_add(args)
    elif args.command == "vet":
        cmd_vet(args)
    elif args.command == "weight-update":
        cmd_weight_update(args)
    elif args.command == "remind":
        cmd_remind(args)
    elif args.command == "annual-cost":
        cmd_annual_cost(args)


if __name__ == "__main__":
    main()
